import base64, contextlib, importlib, importlib.util, inspect, io, json, math, os, sys

sys.dont_write_bytecode = True


def load(name):
    if not name.endswith(".py"):
        return importlib.import_module(name)
    sys.path.insert(0, os.path.dirname(os.path.abspath(name)))
    spec = importlib.util.spec_from_file_location(os.path.basename(name)[:-3], name)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def encode(value):
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        return float(value) if math.isfinite(value) else {"$float": str(float(value))}
    if isinstance(value, str):
        try:
            value.encode()
            return str(value)
        except UnicodeEncodeError:
            return {"$repr": repr(value)}
    if isinstance(value, (bytes, bytearray)):
        return {"$bytes": base64.b64encode(value).decode()}
    if isinstance(value, (list, tuple)):
        return [encode(item) for item in value]
    if isinstance(value, dict):
        return {str(key): encode(item) for key, item in value.items()}
    return {"$repr": repr(value)}


def decode(value):
    if isinstance(value, list):
        return [decode(item) for item in value]
    if isinstance(value, dict):
        if list(value) == ["$float"]:
            return float(value["$float"])
        if list(value) == ["$bytes"]:
            return base64.b64decode(value["$bytes"])
        return {key: decode(item) for key, item in value.items()}
    return value


def type_name(annotation):
    if isinstance(annotation, str):
        annotation = {"bool": bool, "int": int, "float": float, "str": str}.get(annotation)
    if annotation in (bool, int, float, str):
        return annotation.__name__
    origin, args = getattr(annotation, "__origin__", None), getattr(annotation, "__args__", ())
    if origin is list and args:
        return "list " + type_name(args[0])
    if len(args) == 2 and args[1] is type(None):
        return type_name(args[0]) + "?"
    return "any"


def describe(module):
    functions = {}
    for name, function in vars(module).items():
        if name.startswith("_") or not inspect.isfunction(function) or function.__module__ != module.__name__:
            continue
        parameters = inspect.signature(function).parameters.values()
        named = [p for p in parameters if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
        functions[name] = [type_name(p.annotation) for p in named]
    return {"functions": functions}


def answer(module, case):
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        try:
            result = {"ok": encode(getattr(module, case["fn"])(*decode(case["args"])))}
        except (Exception, SystemExit) as error:
            result = {"error": f"{type(error).__name__}: {error}"}
    if printed.getvalue():
        result["printed"] = printed.getvalue()
    return result


with contextlib.redirect_stdout(io.StringIO()):
    module = load(sys.argv[1])
if sys.argv[2:] == ["--describe"]:
    print(json.dumps(describe(module)))
else:
    for line in sys.stdin:
        print(json.dumps(answer(module, json.loads(line))), flush=True)
