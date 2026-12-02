def new_name(filename, date_iso):
    prefix = date_iso[:10] + "_"
    return filename if filename.startswith(prefix) else prefix + filename
