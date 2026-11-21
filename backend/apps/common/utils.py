def oid(instance):
    if instance is None:
        return None
    return str(getattr(instance, "pk", instance))
