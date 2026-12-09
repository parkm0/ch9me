"""Server-side access checks for the operator pages."""

from os import environ
from time import time

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


PLATFORM_OPERATOR = 'platform'


def presentation_mode():
    # Public demo build (no real response data) may run presentation mode off-localhost.
    return (environ.get('CH9_PRESENTATION_MODE') == '1'
            and (st.get_option('server.address') in {'127.0.0.1', '::1', 'localhost'}
                 or environ.get('CH9_PUBLIC_DEMO') == '1'))


def operator_configuration():
    try:
        auth = st.secrets.get('auth', {})
        access = st.secrets.get('operator_access', {})
    except StreamlitSecretNotFoundError:
        return False, {}
    configured = all(auth.get(key) for key in
                     ('redirect_uri', 'cookie_secret', 'client_id', 'client_secret', 'server_metadata_url'))
    return bool(configured and access.get('issuer')), access


def authorized_scope(claims, access, brand_ids):
    if not claims.get('is_logged_in') or not access.get('issuer') or claims.get('iss') != access['issuer']:
        return None
    subject = claims.get('sub')
    expiry = claims.get('exp')
    if not isinstance(subject, str) or not subject or not isinstance(expiry, (int, float)) or not expiry > time():
        return None
    scope = access.get('accounts', {}).get(subject)
    return scope if isinstance(scope, str) and (scope == PLATFORM_OPERATOR or scope in brand_ids) else None
