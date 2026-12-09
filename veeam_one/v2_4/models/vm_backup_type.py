from enum import StrEnum


class VmBackupType(StrEnum):
    BACKUPCOPYIMMEDIATE = "BackupCopyImmediate"
    BACKUPCOPYIMMEDIATEPARENTWORKER = "BackupCopyImmediateParentWorker"
    BACKUPCOPYIMMEDIATEWORKER = "BackupCopyImmediateWorker"
    BACKUPCOPYPERIODIC = "BackupCopyPeriodic"
    BACKUPTOTAPE = "BackupToTape"
    CDPPOLICY = "CDPPolicy"
    HPEVME = "HpeVme"
    KVMBACKUP = "KvmBackup"
    NUTANIXAHVBACKUP = "NutanixAhvBackup"
    OPENSHIFT = "OpenShift"
    PLATFORM9 = "Platform9"
    PROXMOXVEBACKUP = "ProxmoxVeBackup"
    REDHATOPENSTACK = "RedHatOpenStack"
    REPLICATION = "Replication"
    SANGFOR = "Sangfor"
    SCALECOMPUTING = "ScaleComputing"
    UNKNOWN = "Unknown"
    VERGEIO = "VergeIO"
    VIRTUOZZO = "Virtuozzo"
    VMBACKUP = "VMBackup"
    XCPING = "XCPing"

    def __str__(self) -> str:
        return str(self.value)
