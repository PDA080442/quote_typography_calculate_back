def serialize_override(qs, related_field_name):
    """
    Собирает из Override-настроек список {name, price}.
    """
    arr = []
    for setting in qs.all():
        target = getattr(setting, related_field_name)
        # либо code (для формата), либо name
        name = getattr(target, "code", None) or getattr(target, "name")
        price = setting.price
        # decimal преобразует в строку без лишних .00
        price_str = str(price.normalize() if hasattr(price, "normalize") else price)
        arr.append({"name": name, "price": price_str})
    return arr
