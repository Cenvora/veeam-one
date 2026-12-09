from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.application_backup_repository_platform import ApplicationBackupRepositoryPlatform
from ..models.backup_job_status import BackupJobStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="ProtectedApplicationBackupRepositoryInfo")


@_attrs_define
class ProtectedApplicationBackupRepositoryInfo:
    """
    Attributes:
        application_backup_repository_id (int | Unset): ID assigned to an application backup repository.
        application_backup_repository_uid_in_vbr (None | Unset | UUID): UID assigned to an application backup repository
            in Veeam Backup & Replication.
        backup_server_id (int | None | Unset): ID assigned to a Veeam Backup & Replication server.
        backup_server_name (None | str | Unset): Name of a Veeam Backup & Replication server.
        name (None | str | Unset): Name of an application backup repository.
        platform (ApplicationBackupRepositoryPlatform | Unset):
        last_protected_date (datetime.datetime | None | Unset): Date and time when the last restore point was created.
        job_uid (None | Unset | UUID): UID assigned to a job in Veeam Backup & Replication.
        job_name (None | str | Unset): Name of a job.
        restore_points (int | Unset): Number of restore points.
        last_backup_status (BackupJobStatus | Unset):
    """

    application_backup_repository_id: int | Unset = UNSET
    application_backup_repository_uid_in_vbr: None | Unset | UUID = UNSET
    backup_server_id: int | None | Unset = UNSET
    backup_server_name: None | str | Unset = UNSET
    name: None | str | Unset = UNSET
    platform: ApplicationBackupRepositoryPlatform | Unset = UNSET
    last_protected_date: datetime.datetime | None | Unset = UNSET
    job_uid: None | Unset | UUID = UNSET
    job_name: None | str | Unset = UNSET
    restore_points: int | Unset = UNSET
    last_backup_status: BackupJobStatus | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        application_backup_repository_id = self.application_backup_repository_id

        application_backup_repository_uid_in_vbr: None | str | Unset
        if isinstance(self.application_backup_repository_uid_in_vbr, Unset):
            application_backup_repository_uid_in_vbr = UNSET
        elif isinstance(self.application_backup_repository_uid_in_vbr, UUID):
            application_backup_repository_uid_in_vbr = str(self.application_backup_repository_uid_in_vbr)
        else:
            application_backup_repository_uid_in_vbr = self.application_backup_repository_uid_in_vbr

        backup_server_id: int | None | Unset
        if isinstance(self.backup_server_id, Unset):
            backup_server_id = UNSET
        else:
            backup_server_id = self.backup_server_id

        backup_server_name: None | str | Unset
        if isinstance(self.backup_server_name, Unset):
            backup_server_name = UNSET
        else:
            backup_server_name = self.backup_server_name

        name: None | str | Unset
        if isinstance(self.name, Unset):
            name = UNSET
        else:
            name = self.name

        platform: str | Unset = UNSET
        if not isinstance(self.platform, Unset):
            platform = self.platform.value

        last_protected_date: None | str | Unset
        if isinstance(self.last_protected_date, Unset):
            last_protected_date = UNSET
        elif isinstance(self.last_protected_date, datetime.datetime):
            last_protected_date = self.last_protected_date.isoformat()
        else:
            last_protected_date = self.last_protected_date

        job_uid: None | str | Unset
        if isinstance(self.job_uid, Unset):
            job_uid = UNSET
        elif isinstance(self.job_uid, UUID):
            job_uid = str(self.job_uid)
        else:
            job_uid = self.job_uid

        job_name: None | str | Unset
        if isinstance(self.job_name, Unset):
            job_name = UNSET
        else:
            job_name = self.job_name

        restore_points = self.restore_points

        last_backup_status: str | Unset = UNSET
        if not isinstance(self.last_backup_status, Unset):
            last_backup_status = self.last_backup_status.value

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if application_backup_repository_id is not UNSET:
            field_dict["applicationBackupRepositoryId"] = application_backup_repository_id
        if application_backup_repository_uid_in_vbr is not UNSET:
            field_dict["applicationBackupRepositoryUidInVbr"] = application_backup_repository_uid_in_vbr
        if backup_server_id is not UNSET:
            field_dict["backupServerId"] = backup_server_id
        if backup_server_name is not UNSET:
            field_dict["backupServerName"] = backup_server_name
        if name is not UNSET:
            field_dict["name"] = name
        if platform is not UNSET:
            field_dict["platform"] = platform
        if last_protected_date is not UNSET:
            field_dict["lastProtectedDate"] = last_protected_date
        if job_uid is not UNSET:
            field_dict["jobUid"] = job_uid
        if job_name is not UNSET:
            field_dict["jobName"] = job_name
        if restore_points is not UNSET:
            field_dict["restorePoints"] = restore_points
        if last_backup_status is not UNSET:
            field_dict["lastBackupStatus"] = last_backup_status

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        application_backup_repository_id = d.pop("applicationBackupRepositoryId", UNSET)

        def _parse_application_backup_repository_uid_in_vbr(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                application_backup_repository_uid_in_vbr_type_0 = UUID(data)

                return application_backup_repository_uid_in_vbr_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        application_backup_repository_uid_in_vbr = _parse_application_backup_repository_uid_in_vbr(
            d.pop("applicationBackupRepositoryUidInVbr", UNSET)
        )

        def _parse_backup_server_id(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        backup_server_id = _parse_backup_server_id(d.pop("backupServerId", UNSET))

        def _parse_backup_server_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        backup_server_name = _parse_backup_server_name(d.pop("backupServerName", UNSET))

        def _parse_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        name = _parse_name(d.pop("name", UNSET))

        _platform = d.pop("platform", UNSET)
        platform: ApplicationBackupRepositoryPlatform | Unset
        if isinstance(_platform, Unset):
            platform = UNSET
        else:
            platform = ApplicationBackupRepositoryPlatform(_platform)

        def _parse_last_protected_date(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_protected_date_type_0 = datetime.datetime.fromisoformat(data)

                return last_protected_date_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_protected_date = _parse_last_protected_date(d.pop("lastProtectedDate", UNSET))

        def _parse_job_uid(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                job_uid_type_0 = UUID(data)

                return job_uid_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        job_uid = _parse_job_uid(d.pop("jobUid", UNSET))

        def _parse_job_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        job_name = _parse_job_name(d.pop("jobName", UNSET))

        restore_points = d.pop("restorePoints", UNSET)

        _last_backup_status = d.pop("lastBackupStatus", UNSET)
        last_backup_status: BackupJobStatus | Unset
        if isinstance(_last_backup_status, Unset):
            last_backup_status = UNSET
        else:
            last_backup_status = BackupJobStatus(_last_backup_status)

        protected_application_backup_repository_info = cls(
            application_backup_repository_id=application_backup_repository_id,
            application_backup_repository_uid_in_vbr=application_backup_repository_uid_in_vbr,
            backup_server_id=backup_server_id,
            backup_server_name=backup_server_name,
            name=name,
            platform=platform,
            last_protected_date=last_protected_date,
            job_uid=job_uid,
            job_name=job_name,
            restore_points=restore_points,
            last_backup_status=last_backup_status,
        )

        return protected_application_backup_repository_info
