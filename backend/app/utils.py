from .errors import APIError


def json_body():
    from flask import request
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise APIError(400, "BAD_REQUEST", "Request body must be a JSON object.")
    return data
