from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.certificate_full_info import CertificateFullInfo
from ...models.problem_details import ProblemDetails
from ...types import Response


def _get_kwargs(
    thumbprint: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v2.4/certificates/{thumbprint}".format(
            thumbprint=quote(str(thumbprint), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> CertificateFullInfo | ProblemDetails | None:
    if response.status_code == 200:
        response_200 = CertificateFullInfo.from_dict(response.json())

        return response_200

    if response.status_code == 403:
        response_403 = ProblemDetails.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = ProblemDetails.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[CertificateFullInfo | ProblemDetails]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    thumbprint: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CertificateFullInfo | ProblemDetails]:
    """Get Certificate

     Returns a resource representation of a certificate with the specified thumbprint.

    Args:
        thumbprint (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CertificateFullInfo | ProblemDetails]
    """

    kwargs = _get_kwargs(
        thumbprint=thumbprint,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    thumbprint: str,
    *,
    client: AuthenticatedClient | Client,
) -> CertificateFullInfo | ProblemDetails | None:
    """Get Certificate

     Returns a resource representation of a certificate with the specified thumbprint.

    Args:
        thumbprint (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CertificateFullInfo | ProblemDetails
    """

    return sync_detailed(
        thumbprint=thumbprint,
        client=client,
    ).parsed


async def asyncio_detailed(
    thumbprint: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CertificateFullInfo | ProblemDetails]:
    """Get Certificate

     Returns a resource representation of a certificate with the specified thumbprint.

    Args:
        thumbprint (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CertificateFullInfo | ProblemDetails]
    """

    kwargs = _get_kwargs(
        thumbprint=thumbprint,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    thumbprint: str,
    *,
    client: AuthenticatedClient | Client,
) -> CertificateFullInfo | ProblemDetails | None:
    """Get Certificate

     Returns a resource representation of a certificate with the specified thumbprint.

    Args:
        thumbprint (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CertificateFullInfo | ProblemDetails
    """

    return (
        await asyncio_detailed(
            thumbprint=thumbprint,
            client=client,
        )
    ).parsed
