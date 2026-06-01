import operator
from dataclasses import dataclass
from enum import IntEnum
from functools import reduce

import numpy as np
import numpy.typing as npt


class HostLogLevel(IntEnum):
    DEBUG = 1
    INFO = 2
    WARNING = 3
    ERROR = 4
    CRITICAL = 5


@dataclass
class HostLogRecord:
    level: HostLogLevel
    logger_name: str
    message: str
    timestamp: int
    exception: str | None
    stack_info: str | None


@dataclass
class SectionInfo:
    unit: str
    protected: bool
    virtual: bool
    record_count: int
    values_per_record: int
    type: str

    @property
    def shape(self) -> tuple[int, int]:
        return (self.record_count, self.values_per_record)

    @property
    def dtype(self) -> np.dtype:
        return np.dtype(self.type)


@dataclass
class BufferDef:
    type_str: str
    shape: list[int]

    @property
    def size(self) -> int:
        return reduce(operator.mul, self.shape, 1)

    @property
    def capacity(self) -> int:
        return np.dtype(self.type_str).itemsize * self.size


@dataclass
class MemMapArrayInfo:
    id: str
    buffer: BufferDef


@dataclass
class RpcAnalysisTreeNode:
    id: str
    name: str
    title: str
    data_section_name: str
    type_id: str
    ion_data_owner_id: str
    children: "list[RpcAnalysisTreeNode]"


@dataclass
class AnalysisTreeNode:
    id: str
    name: str
    title: str
    data_section_name: str
    type_id: str
    ion_data_owner: "AnalysisTreeNode"  # Root owns own ion data, so never None
    parent: "AnalysisTreeNode | None"
    children: "list[AnalysisTreeNode]"


@dataclass
class RpcHistogramData:
    start: float
    bin_width: float
    values: MemMapArrayInfo


@dataclass
class RpcMassSpectrumData:
    mass_histogram: RpcHistogramData
    background_model: RpcHistogramData


@dataclass
class HistogramData:
    start: float
    bin_width: float
    values: npt.NDArray[np.float32]


@dataclass
class MassSpectrumData:
    mass_histogram: HistogramData
    background_model: HistogramData


# Type alias
IonFormula = dict[str, int]


@dataclass
class Color:
    """RGBA colors in range (0-1)"""

    r: int
    g: int
    b: int
    a: int


@dataclass
class IonRange:
    name: str
    formula: IonFormula
    volume: float
    min: float
    max: float
    color: Color


@dataclass
class DataState:
    valid: bool
    error: bool

    @property
    def ok(self) -> bool:
        """Check if both data is valid and no reported error state"""
        return self.valid and not self.error
