"""QLoRA fine-tuning of the 1.5B child on chat examples. Runs in the Stage C training venv (CUDA torch,
transformers, peft, bitsandbytes); imports nothing from prometheus.

    python train_lora.py --base <hf dir> --data <data.jsonl> --out <round dir> [--resume] [--max-steps N] [--max-tokens N]

Writes <out>/adapter, <out>/merged (fp16, for the GGUF converter) and <out>/metrics.json.
"""
from __future__ import annotations

import argparse
import gc
import importlib.util
import json
from pathlib import Path

import torch
from datasets import Dataset
from torch.utils.checkpoint import checkpoint
from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
from transformers import (AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, DataCollatorForSeq2Seq, Trainer,
                          TrainingArguments)

# with the chunked loss a 2048-token step peaks ~2.8 GB on the 4 GB GPU; 4096 does not fit
MAX_TOKENS = 2048
LOSS_CHUNK = 256
# the eval split (whole tasks held out) lives next to this file; loaded by path, as this venv has no prometheus
_spec = importlib.util.spec_from_file_location("forge_split", Path(__file__).with_name("split.py"))
split = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(split)
TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]


def encode(tok, messages: list[dict], max_tokens: int = MAX_TOKENS) -> dict | None:
    """Token ids of the whole chat; labels only on the assistant reply (the prompt is masked with -100)."""
    # return_dict=False: transformers 5 otherwise returns a BatchEncoding, whose len() is its key count
    prompt = tok.apply_chat_template(messages[:-1], tokenize=True, add_generation_prompt=True, return_dict=False)
    full = tok.apply_chat_template(messages, tokenize=True, return_dict=False)
    if full[:len(prompt)] != prompt or len(full) > max_tokens or len(full) <= len(prompt):
        return None
    return {"input_ids": full, "attention_mask": [1] * len(full), "labels": [-100] * len(prompt) + full[len(prompt):]}


def _chunk_ce(head, h, y):
    return torch.nn.functional.cross_entropy(head(h).float(), y, ignore_index=-100, reduction="sum")


def chunked_loss(model, input_ids, attention_mask, labels, chunk: int = LOSS_CHUNK):
    """Causal-LM loss with the vocab projection done `chunk` tokens at a time under checkpointing, so only one
    chunk's logits (chunk x 152k) ever exist. The stock loss holds them all: ~1.4 GB per 512 tokens."""
    lm = model.get_base_model()
    h = lm.model(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state[:, :-1].flatten(0, 1)
    y = labels[:, 1:].flatten()
    total = sum(checkpoint(_chunk_ce, lm.lm_head, h[i:i + chunk], y[i:i + chunk], use_reentrant=False)
                for i in range(0, h.shape[0], chunk))
    return total / (y != -100).sum().clamp(min=1)


class ChunkedLossTrainer(Trainer):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.model_accepts_loss_kwargs = False  # per-batch mean loss; the Trainer divides by accumulation steps
        self.loss_is_scaled_for_ga = False

    def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
        loss = chunked_loss(model, inputs["input_ids"], inputs["attention_mask"], inputs["labels"])
        return (loss, {"loss": loss}) if return_outputs else loss


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--max-steps", type=int, default=-1)
    ap.add_argument("--epochs", type=float, default=1)
    ap.add_argument("--max-tokens", type=int, default=MAX_TOKENS)
    ap.add_argument("--vram-fraction", type=float, default=0.9)
    args = ap.parse_args()
    # hard cap: over it torch raises OOM, instead of the Windows driver spilling VRAM into shared RAM and
    # stalling the whole machine
    torch.cuda.set_per_process_memory_fraction(args.vram_fraction, 0)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    tok = AutoTokenizer.from_pretrained(args.base)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    rows = [json.loads(line) for line in Path(args.data).read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    kept = [(r, e) for r, e in ((r, encode(tok, r["messages"], args.max_tokens)) for r in rows) if e is not None]
    train_rows, eval_rows = split.split_by_task([dict(r, _enc=e) for r, e in kept], 0.1, seed=0)
    encoded = [r["_enc"] for r in train_rows + eval_rows]
    train_set = Dataset.from_list([r["_enc"] for r in train_rows]).shuffle(seed=0)
    eval_set = Dataset.from_list([r["_enc"] for r in eval_rows])
    print(f"{len(rows)} examples, {len(encoded)} usable (<= {args.max_tokens} tokens): {len(train_set)} train, "
          f"{len(eval_set)} eval", flush=True)

    bf16 = torch.cuda.is_bf16_supported()
    dtype = torch.bfloat16 if bf16 else torch.float16
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=dtype,
                               bnb_4bit_use_double_quant=True)
    model = AutoModelForCausalLM.from_pretrained(args.base, quantization_config=quant, torch_dtype=dtype,
                                                 device_map={"": 0})
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules=TARGETS,
                                             task_type="CAUSAL_LM"))
    targs = TrainingArguments(
        output_dir=str(out / "ckpt"), per_device_train_batch_size=1, per_device_eval_batch_size=1,
        gradient_accumulation_steps=8, num_train_epochs=args.epochs, max_steps=args.max_steps, learning_rate=2e-4,
        lr_scheduler_type="cosine", warmup_steps=0.03, logging_steps=10, save_steps=50, save_total_limit=2,
        eval_strategy="epoch", bf16=bf16, fp16=not bf16, gradient_checkpointing=True, optim="paged_adamw_8bit",
        report_to=[], remove_unused_columns=False, prediction_loss_only=True, seed=0)
    trainer = ChunkedLossTrainer(model=model, args=targs, train_dataset=train_set, eval_dataset=eval_set,
                      data_collator=DataCollatorForSeq2Seq(tok, padding=True, label_pad_token_id=-100))
    ckpts = sorted((out / "ckpt").glob("checkpoint-*"), key=lambda p: int(p.name.split("-")[1]))
    trainer.train(resume_from_checkpoint=str(ckpts[-1]) if args.resume and ckpts else None)
    eval_loss = float(trainer.evaluate()["eval_loss"])
    model.save_pretrained(out / "adapter")
    del trainer, model
    gc.collect()
    torch.cuda.empty_cache()

    # merge in fp16 on the CPU (the 4 GB GPU has no room for a full-precision copy)
    base = AutoModelForCausalLM.from_pretrained(args.base, torch_dtype=torch.float16, device_map={"": "cpu"})
    merged = PeftModel.from_pretrained(base, out / "adapter").merge_and_unload()
    merged.save_pretrained(out / "merged", safe_serialization=True)
    tok.save_pretrained(out / "merged")
    (out / "metrics.json").write_text(json.dumps({"train_examples": len(train_set), "eval_examples": len(eval_set),
                                                  "eval_loss": eval_loss}), encoding="utf-8")
    print(f"eval loss {eval_loss:.4f}; merged model in {out / 'merged'}", flush=True)


if __name__ == "__main__":
    main()
