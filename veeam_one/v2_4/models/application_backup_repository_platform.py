from enum import StrEnum


class ApplicationBackupRepositoryPlatform(StrEnum):
    APPLICATIONBACKUPREPOSITORY = "ApplicationBackupRepository"
    UNKNOWN = "Unknown"

    def __str__(self) -> str:
        return str(self.value)
