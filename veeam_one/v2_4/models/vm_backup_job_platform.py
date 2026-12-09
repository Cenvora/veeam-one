from enum import StrEnum


class VmBackupJobPlatform(StrEnum):
    HPEVME = "HpeVme"
    HYPERV = "HyperV"
    NUTANIX = "Nutanix"
    OPENSHIFT = "OpenShift"
    OVIRTKVM = "OVirtKVM"
    PLATFORM9 = "Platform9"
    PROXMOX = "Proxmox"
    REDHATOPENSTACK = "RedHatOpenStack"
    SANGFOR = "Sangfor"
    UNKNOWN = "Unknown"
    VERGEIO = "VergeIO"
    VIRTUOZZO = "Virtuozzo"
    VSPHERE = "VSphere"
    XCPNG = "XCPng"

    def __str__(self) -> str:
        return str(self.value)
