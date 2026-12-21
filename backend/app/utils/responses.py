"""
FILE: app/utils/responses.py

PURPOSE:
    Builds the single JSON response shape every CyberArena endpoint returns:

        success  -> {"success": true,  "message": "...", "data": {...}}
        failure  -> {"success": false, "message": "...", "error": {"code": "...", "details": {...}}}

WHY IT EXISTS:
    A consistent envelope means the React API client can handle every
    response the same way (one interceptor, one error format).

USED BY:
    Every route module in app/api/*, and app/errors.py for failures.

MODIFICATION:
    Changing the shape here is a breaking API change: update
    frontend/src/services/apiClient.js and docs/API_DOCUMENTATION.md too.
"""
from flask import jsonify


def success(data=None, message: str = "Operation successful", status: int = 200):
    return jsonify({"success": True, "message": message, "data": data if data is not None else {}}), status


def failure(message: str, code: str, status: int, details=None):
    body = {"success": False, "message": message, "error": {"code": code, "status": status}}
    if details is not None:
        body["error"]["details"] = details
    return jsonify(body), status
