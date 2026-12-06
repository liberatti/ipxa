from functools import wraps

from flask import Response
import pycountry
import pycountry_convert as pc

from config import cache_get, cache_set


def cached(prefix):
    """
    Decorator that caches pre-serialized JSON responses in a thread-safe TTLCache.

    Args:
        prefix (str): The prefix to use for the cache key.
    """

    def decorator(f):
        @wraps(f)
        def wrapper(ip, *args, **kwargs):
            cache_key = f"{prefix}:{ip}"
            hit = cache_get(cache_key)
            if hit is not None:
                body_bytes, status_code, headers = hit
                return (
                    Response(body_bytes, status=status_code, mimetype="application/json"),
                    status_code,
                    {**headers, "x-cache": "hit"},
                )
            result = f(ip, *args, **kwargs)
            if isinstance(result, tuple) and len(result) == 3:
                resp, status_code, headers = result
                if status_code == 200 and hasattr(resp, "get_data"):
                    cache_set(cache_key, (resp.get_data(), status_code, dict(headers)))
            return result

        return wrapper

    return decorator


def enrich_country(row):
    """
    Enriches a database row with country name and continent information based on its country code.

    Args:
        row (dict): The database row (dictionary) to enrich.

    Returns:
        dict: The enriched dictionary.
    """
    code = row.get("country_code")

    if not code:
        return row

    # Country
    country = pycountry.countries.get(alpha_2=code)
    if country:
        row["country"] = country.name

    # Continent
    try:
        continent_code = pc.country_alpha2_to_continent_code(code)
        continent_name = pc.convert_continent_code_to_continent_name(continent_code)
        row["continent"] = continent_name
    except Exception:
        row["continent"] = None

    return row
