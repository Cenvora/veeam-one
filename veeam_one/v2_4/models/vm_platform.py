from enum import StrEnum


class VmPlatform(StrEnum):
    CLOUDDIRECTOR = "CloudDirector"
    HPEVME = "HpeVme"
    HYPERV = "HyperV"
    NUTANIXAHV = "NutanixAhv"
    OPENSHIFT = "OpenShift"
    OVIRTKVM = "OVirtKVM"
    PLATFORM9 = "Platform9"
    PROXMOX = "Proxmox"
    REDHATOPENSTACK = "RedHatOpenStack"
    SANGFOR = "Sangfor"
    SCALECOMPUTING = "ScaleComputing"
    UNKNOWN = "Unknown"
    VERGEIO = "VergeIO"
    VIRTUOZZO = "Virtuozzo"
    VSPHERE = "VSphere"
    XCPNG = "XCPng"

    def __str__(self) -> str:
        return str(self.value)
