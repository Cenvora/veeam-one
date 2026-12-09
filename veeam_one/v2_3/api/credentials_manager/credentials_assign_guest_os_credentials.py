from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.credential_assign_guest_request import CredentialAssignGuestRequest
from ...models.guest_assign_info_credential_assign_info import GuestAssignInfoCredentialAssignInfo
from ...models.problem_details import ProblemDetails
from ...types import UNSET, Response, Unset


def _get_kwargs(
    credential_id: int,
    *,
    body: CredentialAssignGuestRequest | Unset = UNSET,
    offset: int | Unset = 0,
    limit: int | Unset = 100,
    filter_: str | Unset = UNSET,
    sort: str | Unset = UNSET,
    select: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["Offset"] = offset

    params["Limit"] = limit

    params["Filter"] = filter_

    params["Sort"] = sort

    params["Select"] = select

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v2.3/credentials/{credential_id}/assign/guest".format(
            credential_id=quote(str(credential_id), safe=""),
        ),
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> GuestAssignInfoCredentialAssignInfo | ProblemDetails | None:
    if response.status_code == 200:
        response_200 = GuestAssignInfoCredentialAssignInfo.from_dict(response.json())

        return response_200

    if response.status_code == 403:
        response_403 = ProblemDetails.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[GuestAssignInfoCredentialAssignInfo | ProblemDetails]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    credential_id: int,
    *,
    client: AuthenticatedClient | Client,
    body: CredentialAssignGuestRequest | Unset = UNSET,
    offset: int | Unset = 0,
    limit: int | Unset = 100,
    filter_: str | Unset = UNSET,
    sort: str | Unset = UNSET,
    select: str | Unset = UNSET,
) -> Response[GuestAssignInfoCredentialAssignInfo | ProblemDetails]:
    """Assign Credentials to VM

     Assigns a credential set to a guest OS of a VM with the specified ID.

    Args:
        credential_id (int):
        offset (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 100.
        filter_ (str | Unset):
        sort (str | Unset):
        select (str | Unset):
        body (CredentialAssignGuestRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GuestAssignInfoCredentialAssignInfo | ProblemDetails]
    """

    kwargs = _get_kwargs(
        credential_id=credential_id,
        body=body,
        offset=offset,
        limit=limit,
        filter_=filter_,
        sort=sort,
        select=select,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    credential_id: int,
    *,
    client: AuthenticatedClient | Client,
    body: CredentialAssignGuestRequest | Unset = UNSET,
    offset: int | Unset = 0,
    limit: int | Unset = 100,
    filter_: str | Unset = UNSET,
    sort: str | Unset = UNSET,
    select: str | Unset = UNSET,
) -> GuestAssignInfoCredentialAssignInfo | ProblemDetails | None:
    """Assign Credentials to VM

     Assigns a credential set to a guest OS of a VM with the specified ID.

    Args:
        credential_id (int):
        offset (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 100.
        filter_ (str | Unset):
        sort (str | Unset):
        select (str | Unset):
        body (CredentialAssignGuestRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GuestAssignInfoCredentialAssignInfo | ProblemDetails
    """

    return sync_detailed(
        credential_id=credential_id,
        client=client,
        body=body,
        offset=offset,
        limit=limit,
        filter_=filter_,
        sort=sort,
        select=select,
    ).parsed


async def asyncio_detailed(
    credential_id: int,
    *,
    client: AuthenticatedClient | Client,
    body: CredentialAssignGuestRequest | Unset = UNSET,
    offset: int | Unset = 0,
    limit: int | Unset = 100,
    filter_: str | Unset = UNSET,
    sort: str | Unset = UNSET,
    select: str | Unset = UNSET,
) -> Response[GuestAssignInfoCredentialAssignInfo | ProblemDetails]:
    """Assign Credentials to VM

     Assigns a credential set to a guest OS of a VM with the specified ID.

    Args:
        credential_id (int):
        offset (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 100.
        filter_ (str | Unset):
        sort (str | Unset):
        select (str | Unset):
        body (CredentialAssignGuestRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GuestAssignInfoCredentialAssignInfo | ProblemDetails]
    """

    kwargs = _get_kwargs(
        credential_id=credential_id,
        body=body,
        offset=offset,
        limit=limit,
        filter_=filter_,
        sort=sort,
        select=select,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    credential_id: int,
    *,
    client: AuthenticatedClient | Client,
    body: CredentialAssignGuestRequest | Unset = UNSET,
    offset: int | Unset = 0,
    limit: int | Unset = 100,
    filter_: str | Unset = UNSET,
    sort: str | Unset = UNSET,
    select: str | Unset = UNSET,
) -> GuestAssignInfoCredentialAssignInfo | ProblemDetails | None:
    """Assign Credentials to VM

     Assigns a credential set to a guest OS of a VM with the specified ID.

    Args:
        credential_id (int):
        offset (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 100.
        filter_ (str | Unset):
        sort (str | Unset):
        select (str | Unset):
        body (CredentialAssignGuestRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GuestAssignInfoCredentialAssignInfo | ProblemDetails
    """

    return (
        await asyncio_detailed(
            credential_id=credential_id,
            client=client,
            body=body,
            offset=offset,
            limit=limit,
            filter_=filter_,
            sort=sort,
            select=select,
        )
    ).parsed
