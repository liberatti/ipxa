import traceback
from typing import Dict

import bcrypt
import jwt
from api.middleware.controllers.base_controller import (
    response_data,
    response_ok,
    response_error_parse,
    response_error_401
)
from api.middleware.jwt_manager import JWTManager
from flask import Blueprint, request, Response, make_response
from marshmallow import ValidationError

from api.repository.oauth_model import OIDCToken, UserDao
from config import APP_CONTEXT, JWT_EXPIRE

REFRESH_COOKIE_NAME = "ipxa_refresh_token"
REFRESH_COOKIE_PATH = f"{APP_CONTEXT}/api/oauth"
REFRESH_COOKIE_MAX_AGE = 86400


def _set_refresh_cookie(resp, refresh_token: str) -> Response:
    """Attaches the refresh token as an HttpOnly cookie to the response."""
    flask_resp = make_response(resp)
    flask_resp.set_cookie(
        REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=request.is_secure,
        samesite="Lax",
        path=REFRESH_COOKIE_PATH,
        max_age=REFRESH_COOKIE_MAX_AGE,
    )
    return flask_resp


routes = Blueprint("oauth", __name__)


@routes.route("/401", methods=["GET"])
def forbidden() -> Response:
    """
    Returns a 401 Unauthorized error response.

    Returns:
        Response: A Flask Response object with a 401 status code.
    """
    return response_error_401()


@routes.route("/token", methods=["GET"])
def refresh_token() -> Response:
    """
    Refreshes the access token using a valid refresh token from the request.

    Returns:
        Response: A Flask Response object containing the new access and refresh tokens or an error message.
    """
    try:
        jwt_mgr = JWTManager.get_current_instance()
        r_token = jwt_mgr.get_refresh_token_from_request()
        if not r_token:
            return response_error_401(msg="Missing refresh token")

        payload = jwt_mgr.decode(r_token)
        with UserDao() as dao:
            user = dao.get_by_id(payload["sub"])
        if not user:
            return response_error_401(msg="Authorization failed")

        token_payload = _create_oidc_token(user)
        resp = response_data(token_payload, schema=OIDCToken())
        return _set_refresh_cookie(resp, token_payload["refresh_token"])
    except jwt.ExpiredSignatureError:
        return response_error_401(msg="Refresh token expired")
    except jwt.InvalidTokenError as err:
        return response_error_401(msg=f"Invalid refresh token: {err}")
    except Exception:
        return response_error_401(msg="Authorization failed for token", details=traceback.format_exc())


@routes.route("/logout", methods=["DELETE"])
def logout() -> Response:
    """Clears the HttpOnly refresh token cookie."""
    resp = make_response(response_ok("Logged out"))
    resp.delete_cookie(REFRESH_COOKIE_NAME, path=REFRESH_COOKIE_PATH)
    return resp


@routes.route("/login", methods=["POST"])
def login() -> Response:
    """
    Authenticates a user with email and password and returns OIDC tokens.

    Returns:
        Response: A Flask Response object containing the OIDC tokens or an error message.
    """
    try:
        with UserDao() as dao:
            user_dict = dao.json_load(request.json)
            user = dao.get_by_email(user_dict["email"])
            if user and bcrypt.checkpw(
                    user_dict["password"].encode("utf8"),
                    user["password"].encode("utf8")
            ):
                token_payload = _create_oidc_token(user)
                resp = response_data(token_payload, schema=OIDCToken())
                return _set_refresh_cookie(resp, token_payload["refresh_token"])

            return response_error_401("Sign in failed")
    except ValidationError as err:
        return response_error_parse(err)


def _create_oidc_token(user: Dict) -> Dict:
    """
    Creates an OIDC token dictionary for a given user.

    Args:
        user (Dict): The user dictionary.

    Returns:
        Dict: A dictionary containing access and refresh tokens, expiration time, and token type.
    """
    if "password" in user:
        user.pop("password")
    return {
        "access_token": JWTManager.get_current_instance().create_access_token(str(user["_id"]), authorities=[user['role']], profile=user),
        "refresh_token": JWTManager.get_current_instance().create_refresh_token(str(user['_id']) if '_id' in user else user['email']),
        "expires_in": JWT_EXPIRE,
        "token_type": 'bearer'
    }
