from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline


def train(texts, labels):
    return make_pipeline(CountVectorizer(), MultinomialNB()).fit(texts, labels)


def predict(model, texts):
    return [int(x) for x in model.predict(texts)]
