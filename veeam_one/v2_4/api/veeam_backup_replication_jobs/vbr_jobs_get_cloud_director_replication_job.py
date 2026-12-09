from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cloud_director_replication_job_info import CloudDirectorReplicationJobInfo
from ...models.problem_details import ProblemDetails
from ...types import Response


def _get_kwargs(
    cloud_director_replication_job_uid: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v2.4/vbrJobs/cloudDirectorReplicationJobs/{cloud_director_replication_job_uid}".format(
            cloud_director_replication_job_uid=quote(str(cloud_director_replication_job_uid), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> CloudDirectorReplicationJobInfo | ProblemDetails | None:
    if response.status_code == 200:
        response_200 = CloudDirectorReplicationJobInfo.from_dict(response.json())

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
) -> Response[CloudDirectorReplicationJobInfo | ProblemDetails]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    cloud_director_replication_job_uid: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CloudDirectorReplicationJobInfo | ProblemDetails]:
    """Get VMware Cloud Director Replication Job

     Returns a resource representation of a VMware Cloud Director replication job with the specified UID.

    Args:
        cloud_director_replication_job_uid (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CloudDirectorReplicationJobInfo | ProblemDetails]
    """

    kwargs = _get_kwargs(
        cloud_director_replication_job_uid=cloud_director_replication_job_uid,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    cloud_director_replication_job_uid: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CloudDirectorReplicationJobInfo | ProblemDetails | None:
    """Get VMware Cloud Director Replication Job

     Returns a resource representation of a VMware Cloud Director replication job with the specified UID.

    Args:
        cloud_director_replication_job_uid (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CloudDirectorReplicationJobInfo | ProblemDetails
    """

    return sync_detailed(
        cloud_director_replication_job_uid=cloud_director_replication_job_uid,
        client=client,
    ).parsed


async def asyncio_detailed(
    cloud_director_replication_job_uid: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CloudDirectorReplicationJobInfo | ProblemDetails]:
    """Get VMware Cloud Director Replication Job

     Returns a resource representation of a VMware Cloud Director replication job with the specified UID.

    Args:
        cloud_director_replication_job_uid (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CloudDirectorReplicationJobInfo | ProblemDetails]
    """

    kwargs = _get_kwargs(
        cloud_director_replication_job_uid=cloud_director_replication_job_uid,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    cloud_director_replication_job_uid: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CloudDirectorReplicationJobInfo | ProblemDetails | None:
    """Get VMware Cloud Director Replication Job

     Returns a resource representation of a VMware Cloud Director replication job with the specified UID.

    Args:
        cloud_director_replication_job_uid (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CloudDirectorReplicationJobInfo | ProblemDetails
    """

    return (
        await asyncio_detailed(
            cloud_director_replication_job_uid=cloud_director_replication_job_uid,
            client=client,
        )
    ).parsed
