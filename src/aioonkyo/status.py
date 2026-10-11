"""Status messages."""

from collections.abc import Iterable
from dataclasses import dataclass, field
import re
import typing
from typing import ClassVar, Self, TypeAlias

from .message import CheckParamZonesMixin, KnownMessage, RawMessage
from .message_code import Code, Kind, Zone
from .parameter import (
    DestinationArea,
    HDMIOutputParam,
    InputSourceParam,
    ListeningModeParam,
    MutingParam,
    ParamEnum,
    ParamNumeric,
    PowerParam,
    TemperatureParam,
    TemporaryChannelLevelNumeric,
    ToneParam,
    TunerPresetParam,
    VolumeParamNumeric,
)


@dataclass
class _KnownStatus(KnownMessage):
    zone: Zone = field(init=False)  # actual implementation in super class, here only for repr
    code: Code = field(repr=False)
    parameter: bytes = field(repr=False)


@dataclass
class _ParamStatus[ParamT: ParamEnum](_KnownStatus):
    kind: ClassVar[Kind]

    Param: ClassVar[type[ParamT]]  # type: ignore[misc] # "ClassVar cannot contain type variables"
    param: ParamT

    __match_args__ = ("param",)

    @classmethod
    def parse(cls, code: Code, parameter: bytes) -> Self:
        param = cls.Param.parse(parameter)
        self = cls(code, parameter, param)
        self._validate(param=param)
        return self


class PowerStatus(_ParamStatus[PowerParam]):
    kind: ClassVar[Kind] = Kind.POWER
    Param: TypeAlias = PowerParam


class MutingStatus(_ParamStatus[MutingParam]):
    kind: ClassVar[Kind] = Kind.MUTING
    Param: TypeAlias = MutingParam


class InputSourceStatus(CheckParamZonesMixin, _ParamStatus[InputSourceParam]):
    kind: ClassVar[Kind] = Kind.INPUT_SOURCE
    Param: TypeAlias = InputSourceParam


class ListeningModeStatus(CheckParamZonesMixin, _ParamStatus[ListeningModeParam]):
    kind: ClassVar[Kind] = Kind.LISTENING_MODE
    Param: TypeAlias = ListeningModeParam


class HDMIOutputStatus(_ParamStatus[HDMIOutputParam]):
    kind: ClassVar[Kind] = Kind.HDMI_OUTPUT
    Param: TypeAlias = HDMIOutputParam


@dataclass
class _NumericStatus(_KnownStatus):
    kind: ClassVar[Kind]

    Param: ClassVar[ParamNumeric]
    param: int

    __match_args__ = ("param",)

    @classmethod
    def parse(cls, code: Code, parameter: bytes) -> Self:
        param = cls.Param.parse(parameter)
        self = cls(code, parameter, param)
        self._validate()
        return self


class VolumeStatus(_NumericStatus):
    kind: ClassVar[Kind] = Kind.VOLUME
    Param: TypeAlias = VolumeParamNumeric


class TunerPresetStatus(_NumericStatus):
    kind: ClassVar[Kind] = Kind.TUNER_PRESET
    Param: TypeAlias = TunerPresetParam


@dataclass
class _ToneStatus(_KnownStatus):
    kind: ClassVar[Kind] = Kind.TONE

    bass: int
    treble: int

    __match_args__ = ("bass", "treble")

    _regex: ClassVar[re.Pattern[bytes]] = re.compile(rb"B(?P<bass>.+?)T(?P<treble>.+)")

    @classmethod
    def parse(cls, code: Code, parameter: bytes) -> Self:
        match = cls._regex.fullmatch(parameter)

        if match is None:
            raise ValueError(f"Regex match fail in {cls.__name__}")

        bass = ToneParam.parse(match["bass"])
        treble = ToneParam.parse(match["treble"])

        self = cls(code, parameter, bass, treble)
        self._validate()
        return self


class ToneStatus(_ToneStatus):
    # TypeAlias doesn't work in dataclasses
    Param: TypeAlias = ToneParam


@dataclass
class _TemperatureStatus(_KnownStatus):
    kind: ClassVar[Kind] = Kind.TEMPERATURE

    celsius: int
    fahrenheit: int

    __match_args__ = ("celsius",)

    _regex: ClassVar[re.Pattern[bytes]] = re.compile(rb"F(?P<fahrenheit>.+?)C(?P<celsius>.+)")

    @classmethod
    def parse(cls, code: Code, parameter: bytes) -> Self:
        match = cls._regex.fullmatch(parameter)

        if match is None:
            raise ValueError(f"Regex match fail in {cls.__name__}")

        celsius = TemperatureParam.parse(match["celsius"])
        fahrenheit = TemperatureParam.parse(match["fahrenheit"])

        self = cls(code, parameter, celsius, fahrenheit)
        self._validate()
        return self


class TemperatureStatus(_TemperatureStatus):
    # TypeAlias doesn't work in dataclasses
    Param: TypeAlias = TemperatureParam


@dataclass(match_args=False)
class _ChannelMutingStatus(_KnownStatus):
    kind: ClassVar[Kind] = Kind.CHANNEL_MUTING

    front_left: MutingParam
    front_right: MutingParam
    center: MutingParam
    surround_left: MutingParam
    surround_right: MutingParam
    surround_back_left: MutingParam
    surround_back_right: MutingParam
    subwoofer: MutingParam
    height_1_left: MutingParam
    height_1_right: MutingParam
    height_2_left: MutingParam
    height_2_right: MutingParam
    subwoofer_2: MutingParam

    @classmethod
    def parse(cls, code: Code, parameter: bytes) -> Self:
        if len(parameter) != 13 * 2:
            raise ValueError(f"Incorrect number of values in {cls.__name__}")

        values = (MutingParam.parse(parameter[i : i + 2]) for i in range(0, len(parameter), 2))

        self = cls(code, parameter, *values)
        self._validate()
        return self


class ChannelMutingStatus(_ChannelMutingStatus):
    # TypeAlias doesn't work in dataclasses
    Param: TypeAlias = MutingParam


@dataclass(match_args=False)
class _TemporaryChannelLevelStatus(_KnownStatus):
    kind: ClassVar[Kind] = Kind.TEMPORARY_CHANNEL_LEVEL

    front_left: int | None
    front_right: int | None
    center: int | None
    surround_left: int | None
    surround_right: int | None
    surround_back_left: int | None
    surround_back_right: int | None
    subwoofer: int | None
    height_1_left: int | None
    height_1_right: int | None
    height_2_left: int | None
    height_2_right: int | None
    subwoofer_2: int | None

    @classmethod
    def parse(cls, code: Code, parameter: bytes) -> Self:
        if len(parameter) != 13 * 3:
            raise ValueError(f"Incorrect number of values in {cls.__name__}")

        values = (
            TemporaryChannelLevelNumeric.parse(parameter[i : i + 3])
            for i in range(0, len(parameter), 3)
        )

        self = cls(code, parameter, *values)
        self._validate()
        return self


class TemporaryChannelLevelStatus(_TemporaryChannelLevelStatus):
    # TypeAlias doesn't work in dataclasses
    Param: TypeAlias = TemporaryChannelLevelNumeric


@dataclass(match_args=False)
class AudioInformationStatus(_KnownStatus):
    kind: ClassVar[Kind] = Kind.AUDIO_INFORMATION

    audio_input_port: str | None = None
    input_signal_format: str | None = None
    input_frequency: str | None = None
    input_channels: str | None = None
    listening_mode: str | None = None
    output_channels: str | None = None
    output_frequency: str | None = None
    precision_quartz_lock_system: str | None = None
    auto_phase_control_delay: str | None = None
    auto_phase_control_phase: str | None = None
    upmix_mode: str | None = None

    @classmethod
    def parse(cls, code: Code, parameter: bytes) -> Self:
        values = parameter.split(b",")

        if values[-1] != b"":
            raise ValueError(f"No trailing comma in {cls.__name__}")
        values = values[:-1]

        if len(values) == 0:
            raise ValueError(f"No values in {cls.__name__}")
        if len(values) > 11:
            raise ValueError(f"Too many values in {cls.__name__}")

        decoded_values = [value.decode() for value in values]
        self = cls(code, parameter, *decoded_values)
        self._validate()
        return self


@dataclass(match_args=False)
class VideoInformationStatus(_KnownStatus):
    kind: ClassVar[Kind] = Kind.VIDEO_INFORMATION

    video_input_port: str | None = None
    input_resolution: str | None = None
    input_color_schema: str | None = None
    input_color_depth: str | None = None
    video_output_port: str | None = None
    output_resolution: str | None = None
    output_color_schema: str | None = None
    output_color_depth: str | None = None
    picture_mode: str | None = None
    input_hdr: str | None = None

    @classmethod
    def parse(cls, code: Code, parameter: bytes) -> Self:
        values = parameter.split(b",")

        if values[-1] != b"":
            raise ValueError(f"No trailing comma in {cls.__name__}")
        values = values[:-1]

        if len(values) == 0:
            raise ValueError(f"No values in {cls.__name__}")
        if len(values) > 10:
            raise ValueError(f"Too many values in {cls.__name__}")

        decoded_values = [value.decode() for value in values]
        self = cls(code, parameter, *decoded_values)
        self._validate()
        return self


@dataclass
class FLDisplayStatus(_KnownStatus):
    kind: ClassVar[Kind] = Kind.FL_DISPLAY

    param: str

    __match_args__ = ("param",)

    _special_chars: ClassVar[dict[int, str]] = {
        0x08: "↑",
        0x09: "↓",
        0x0A: "←",
        0x0B: "→",
        0x12: "◗",  # Dolby Logo Left
        0x13: "◖",  # Dolby Logo Right
        # 0x14: "Ⅱ",  # "⏸"?
        # 0x15: "Ω",  # "⏹"?
        0x1A: "⏵",
        0x1B: "⏸",
        0x7F: "▮",  # Cursor
        0x80: "👤",  # Artist
        0x81: "🖸",  # Album
        0x82: "🗀",  # Folder
        0x83: "♫",  # Song
        0x84: "Tr̄",  # Track
        0x90: ".⁰",
        0x91: ".¹",
        0x92: ".²",
        0x93: ".³",
        0x94: ".⁴",
        0x95: ".⁵",
        0x96: ".⁶",
        0x97: ".⁷",
        0x98: ".⁸",
        0x99: ".⁹",
    }

    @classmethod
    def parse(cls, code: Code, parameter: bytes) -> Self:
        if len(parameter) % 2 != 0:
            raise ValueError(f"Odd number of characters {len(parameter)} in {cls.__name__}")

        pairs = (parameter[i : i + 2] for i in range(0, len(parameter), 2))

        special_chars = cls._special_chars

        def translate() -> Iterable[str]:
            for pair in pairs:
                pair_int = int(pair, 16)
                if 0x20 <= pair_int <= 0x7E or 0xA1 <= pair_int <= 0xFF:
                    yield chr(pair_int)
                elif pair_int in special_chars:
                    yield special_chars[pair_int]
                else:
                    raise ValueError(f"Invalid character {pair!r} in {cls.__name__}")

        text = "".join(translate())
        self = cls(code, parameter, text)
        self._validate()
        return self


@dataclass(match_args=False)
class DiscoveryStatus(_KnownStatus):
    kind: ClassVar[Kind] = Kind.DISCOVERY

    model_name: str
    iscp_port: int
    destination_area: DestinationArea
    identifier: str

    _regex: ClassVar[re.Pattern[bytes]] = re.compile(
        rb"""
            (?P<model_name>[^/]{1,64})/
            (?P<iscp_port>\d{5})/
            (?P<destination_area>[A-Z]{2})/
            (?P<identifier>.{1,12})
        """,
        re.VERBOSE,
    )

    @classmethod
    def parse(cls, code: Code, parameter: bytes) -> Self:
        match = cls._regex.fullmatch(parameter)

        if match is None:
            raise ValueError(f"Regex match fail in {cls.__name__}")

        self = cls(
            code=code,
            parameter=parameter,
            model_name=match["model_name"].decode(),
            iscp_port=int(match["iscp_port"]),
            destination_area=DestinationArea(match["destination_area"].decode()),
            identifier=match["identifier"].decode(),
        )
        self._validate()
        return self


@dataclass
class _StringStatus(_KnownStatus):
    kind: ClassVar[Kind]
    value: str

    __match_args__ = ("value",)

    @classmethod
    def parse(cls, code: Code, parameter: bytes) -> Self:
        # eISCP parameters can be encoded in various ways, but utf-8 is a safe bet for modern ones.
        # Older models might use latin-1 or shift-jis.
        try:
            value = parameter.decode("utf-8").strip()
        except UnicodeDecodeError:
            value = parameter.decode("latin-1").strip()
        self = cls(code, parameter, value)
        self._validate()
        return self


class NetArtistStatus(_StringStatus):
    kind: ClassVar[Kind] = Kind.NET_ARTIST


class NetAlbumStatus(_StringStatus):
    kind: ClassVar[Kind] = Kind.NET_ALBUM


class NetTitleStatus(_StringStatus):
    kind: ClassVar[Kind] = Kind.NET_TITLE


class NetMenuStatus(_StringStatus):
    kind: ClassVar[Kind] = Kind.NET_MENU

    _services: ClassVar[dict[str, str]] = {
        "00": "Music Server (DLNA)",
        "01": "My Favorite",
        "02": "vTuner",
        "03": "SiriusXM",
        "04": "Pandora",
        "05": "Rhapsody",
        "06": "Last.fm",
        "07": "Napster",
        "08": "Slacker",
        "09": "Mediafly",
        "0A": "Spotify",
        "0B": "AUPEO!",
        "0C": "radiko",
        "0D": "e-onkyo",
        "0E": "TuneIn",
        "0F": "MP3tunes",
        "10": "Simfy",
        "11": "Home Media",
        "12": "Deezer",
        "13": "iHeartRadio",
        "18": "AirPlay",
        "1A": "Onkyo Music",
        "1B": "TIDAL",
        "41": "FireConnect",
        "F0": "USB (Front)",
        "F1": "USB (Rear)",
        "F2": "Internet Radio",
        "F3": "NET",
        "F4": "Bluetooth",
    }

    @property
    def service_code(self) -> str | None:
        """Return the two-character service code reported by NMS."""
        return self.value[-2:].upper() if len(self.value) >= 9 else None

    @property
    def service(self) -> str | None:
        """Return the known service name reported by NMS."""
        service_code = self.service_code
        if service_code is None:
            return None
        return self._services.get(service_code)


class NetTimeStatus(_StringStatus):
    kind: ClassVar[Kind] = Kind.NET_TIME

    @property
    def elapsed_time(self) -> str | None:
        """Return the elapsed playback time from the NTM response."""
        return self.value.split("/", maxsplit=1)[0] if "/" in self.value else None

    @property
    def track_time(self) -> str | None:
        """Return the total track time from the NTM response."""
        return self.value.split("/", maxsplit=1)[1] if "/" in self.value else None


class NetPlayStatus(_StringStatus):
    kind: ClassVar[Kind] = Kind.NET_PLAY_STATUS

    @property
    def playback_state(self) -> str | None:
        """Return the current NET/USB playback state."""
        return {
            "S": "stopped",
            "P": "playing",
            "p": "paused",
            "F": "fast_forward",
            "R": "rewinding",
            "E": "ended",
        }.get(self.value[:1])

    @property
    def repeat_mode(self) -> str | None:
        """Return the current NET/USB repeat mode."""
        return {"-": "off", "R": "all", "F": "folder", "1": "one"}.get(
            self.value[1:2]
        )

    @property
    def shuffle_mode(self) -> str | None:
        """Return the current NET/USB shuffle mode."""
        return {"-": "off", "S": "all", "A": "album", "F": "folder"}.get(
            self.value[2:3]
        )


class NetTrackStatus(_StringStatus):
    kind: ClassVar[Kind] = Kind.NET_TRACK

    @property
    def track_number(self) -> int | None:
        """Return the current track number, if known."""
        current, _, _ = self.value.partition("/")
        return int(current) if current.isdigit() else None

    @property
    def total_tracks(self) -> int | None:
        """Return the total number of tracks, if known."""
        _, separator, total = self.value.partition("/")
        return int(total) if separator and total.isdigit() else None


@dataclass
class NetJacketArtStatus(_KnownStatus):
    kind: ClassVar[Kind] = Kind.NET_JACKET_ART

    image_type: int
    packet_flag: int
    data: str

    __match_args__ = ("image_type", "packet_flag", "data")

    @property
    def media_image_url(self) -> str | None:
        """Return the jacket-art URL when NJA reports a URL image."""
        if self.image_type != 2 or not self.data.startswith(
            ("http://", "https://")
        ):
            return None
        return self.data

    @classmethod
    def parse(cls, code: Code, parameter: bytes) -> Self:
        # tp{xx...} where t is type, p is flag
        # or special values like 'LINK', 'ENA', etc.
        try:
            image_type_raw = parameter[0:1]
            packet_flag_raw = parameter[1:2]
            # Check if t and p are numeric
            if image_type_raw.isdigit() and packet_flag_raw in b"012-":
                image_type = int(image_type_raw)
                # packet_flag can be '-' which we'll treat as a special value (e.g., 9)
                packet_flag = int(packet_flag_raw) if packet_flag_raw.isdigit() else 9
                data = parameter[2:].decode("ascii")
            else:
                # Handle things like 'LINK', 'ENA', 'DIS'
                # We'll treat them as image_type 9 (Special)
                image_type = 9
                packet_flag = 9
                data = parameter.decode("ascii").strip()

        except (ValueError, IndexError, UnicodeDecodeError):
            image_type = 9
            packet_flag = 9
            data = parameter.hex()

        self = cls(code, parameter, image_type, packet_flag, data)
        self._validate()
        return self


@dataclass
class NotAvailableStatus(_KnownStatus):
    kind: Kind = field()

    __match_args__ = ("kind",)

    @classmethod
    def parse(cls, code: Code, parameter: bytes) -> Self:
        self = cls(code, parameter, code.kind)
        self._validate()
        return self


type ValidStatus = (
    PowerStatus
    | MutingStatus
    | InputSourceStatus
    | ListeningModeStatus
    | HDMIOutputStatus
    | VolumeStatus
    | TunerPresetStatus
    | ToneStatus
    | TemperatureStatus
    | ChannelMutingStatus
    | TemporaryChannelLevelStatus
    | AudioInformationStatus
    | VideoInformationStatus
    | FLDisplayStatus
    | DiscoveryStatus
    | NetArtistStatus
    | NetAlbumStatus
    | NetTitleStatus
    | NetMenuStatus
    | NetTimeStatus
    | NetPlayStatus
    | NetTrackStatus
    | NetJacketArtStatus
)

type KnownStatus = ValidStatus | NotAvailableStatus


class RawStatus(RawMessage):
    pass


type Status = KnownStatus | RawStatus


_status_classes_list: tuple[ValidStatus, ...] = typing.get_args(ValidStatus.__value__)
status_classes = {cls.kind: cls for cls in _status_classes_list}
