import importlib

import httpx2
import pytest

from veeam_one.client import VeeamClient
from veeam_one.versions import VERSION_TO_PACKAGE


def test_version_mapping():
    assert VERSION_TO_PACKAGE["2.3"] == "veeam_one.v2_3"
    assert VERSION_TO_PACKAGE["2.4"] == "veeam_one.v2_4"


@pytest.mark.parametrize("version", sorted(VERSION_TO_PACKAGE))
def test_package_has_the_modules_the_client_loads(version):
    """VeeamClient imports these by name at runtime; a regeneration that renames one breaks login."""
    package = VERSION_TO_PACKAGE[version]
    client_module = importlib.import_module(f"{package}.client")
    assert client_module.Client and client_module.AuthenticatedClient
    importlib.import_module(f"{package}.api.authentication.authentication_create_token")
    body = importlib.import_module(f"{package}.models.authentication_create_token_data_body")
    grant = importlib.import_module(
        f"{package}.models.authentication_create_token_data_body_grant_type"
    )
    assert body.AuthenticationCreateTokenDataBody
    assert grant.AuthenticationCreateTokenDataBodyGrantType.PASSWORD
    assert grant.AuthenticationCreateTokenDataBodyGrantType.REFRESH_TOKEN


@pytest.mark.parametrize("version", sorted(VERSION_TO_PACKAGE))
def test_generated_client_uses_httpx2(version):
    module = importlib.import_module(f"{VERSION_TO_PACKAGE[version]}.client")
    client = module.Client(base_url="https://one.example")
    assert isinstance(client.get_async_httpx_client(), httpx2.AsyncClient)


@pytest.mark.parametrize("version", sorted(VERSION_TO_PACKAGE))
def test_login_is_sent_form_encoded(version):
    """The password grant goes as a form, without a hand-set multipart boundary."""
    package = VERSION_TO_PACKAGE[version]
    operation = importlib.import_module(f"{package}.api.authentication.authentication_create_token")
    body_cls = importlib.import_module(
        f"{package}.models.authentication_create_token_data_body"
    ).AuthenticationCreateTokenDataBody
    grant = importlib.import_module(
        f"{package}.models.authentication_create_token_data_body_grant_type"
    ).AuthenticationCreateTokenDataBodyGrantType

    kwargs = operation._get_kwargs(
        body=body_cls(grant_type=grant.PASSWORD, username="u", password="p")
    )

    assert kwargs["headers"]["Content-Type"] == "application/x-www-form-urlencoded"
    assert kwargs["data"]["grant_type"] == "password"


def test_v2_4_adds_application_backup_repositories():
    client = VeeamClient("https://one.example", token="x", api_version="2.4")
    namespace = client.api("veeam_backup_replication_protected_data")
    assert namespace.protected_data_vbr_get_all_application_backup_repositories.__name__ == "asyncio"


def test_requires_credentials():
    with pytest.raises(ValueError):
        VeeamClient("https://one.example")


def test_rejects_unknown_version():
    with pytest.raises(ValueError):
        VeeamClient("https://one.example", token="x", api_version="9.9")


def test_api_namespace():
    client = VeeamClient("https://one.example", token="x")
    operation = client.api("about").get_about
    assert operation.__name__ == "asyncio"


def test_accepts_an_ssl_context():
    import ssl

    context = ssl.create_default_context()
    client = VeeamClient("https://one.example", token="x", verify_ssl=context)
    assert client.verify_ssl is context
