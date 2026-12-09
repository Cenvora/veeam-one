from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.backup_server_info import BackupServerInfo
from ...models.problem_details import ProblemDetails
from ...types import Response


def _get_kwargs(
    backup_server_id: int,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v2.3/vbr/backupServers/{backup_server_id}".format(
            backup_server_id=quote(str(backup_server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> BackupServerInfo | ProblemDetails | None:
    if response.status_code == 200:
        response_200 = BackupServerInfo.from_dict(response.json())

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
) -> Response[BackupServerInfo | ProblemDetails]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    backup_server_id: int,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BackupServerInfo | ProblemDetails]:
    """Get Veeam Backup & Replication Server

     Returns a resource representation of a connected Veeam Backup & Replication server with the
    specified ID.

    Args:
        backup_server_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BackupServerInfo | ProblemDetails]
    """

    kwargs = _get_kwargs(
        backup_server_id=backup_server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    backup_server_id: int,
    *,
    client: AuthenticatedClient | Client,
) -> BackupServerInfo | ProblemDetails | None:
    """Get Veeam Backup & Replication Server

     Returns a resource representation of a connected Veeam Backup & Replication server with the
    specified ID.

    Args:
        backup_server_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BackupServerInfo | ProblemDetails
    """

    return sync_detailed(
        backup_server_id=backup_server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    backup_server_id: int,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BackupServerInfo | ProblemDetails]:
    """Get Veeam Backup & Replication Server

     Returns a resource representation of a connected Veeam Backup & Replication server with the
    specified ID.

    Args:
        backup_server_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BackupServerInfo | ProblemDetails]
    """

    kwargs = _get_kwargs(
        backup_server_id=backup_server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    backup_server_id: int,
    *,
    client: AuthenticatedClient | Client,
) -> BackupServerInfo | ProblemDetails | None:
    """Get Veeam Backup & Replication Server

     Returns a resource representation of a connected Veeam Backup & Replication server with the
    specified ID.

    Args:
        backup_server_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BackupServerInfo | ProblemDetails
    """

    return (
        await asyncio_detailed(
            backup_server_id=backup_server_id,
            client=client,
        )
    ).parsed
