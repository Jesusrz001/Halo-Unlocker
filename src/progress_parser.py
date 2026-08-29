#!/usr/bin/env python3
"""Parser and serializer for Halo: Campaign Evolved Progress.sav (UE 5.5 GVAS).

See format.md for the on-disk layout this implements.
"""

from __future__ import annotations

import struct
import sys
from dataclasses import dataclass, field
from typing import Any


class SaveToolError(Exception):
    pass


class ParseError(SaveToolError):
    pass


class UnknownPropertyType(SaveToolError):
    pass


class UnknownStructType(SaveToolError):
    pass


class TagFlags:
    NONE = 0x00
    HAS_ARRAY_INDEX = 0x01
    HAS_PROPERTY_GUID = 0x02
    HAS_PROPERTY_EXTENSIONS = 0x04
    HAS_BINARY_OR_NATIVE_SERIALIZE = 0x08
    BOOL_TRUE = 0x10
    SKIPPED_SERIALIZE = 0x20

    KNOWN = 0x3F

    @staticmethod
    def describe(flags: int) -> str:
        names = [
            (TagFlags.HAS_ARRAY_INDEX, "ArrayIndex"),
            (TagFlags.HAS_PROPERTY_GUID, "PropertyGuid"),
            (TagFlags.HAS_PROPERTY_EXTENSIONS, "Extensions"),
            (TagFlags.HAS_BINARY_OR_NATIVE_SERIALIZE, "NativeSerialize"),
            (TagFlags.BOOL_TRUE, "BoolTrue"),
            (TagFlags.SKIPPED_SERIALIZE, "Skipped"),
        ]
        hit = [n for bit, n in names if flags & bit]
        return "|".join(hit) if hit else "None"


@dataclass(frozen=True)
class FStr:
    text: str
    wide: bool = False
    raw: bytes | None = None

    @classmethod
    def of(cls, text: str) -> FStr:
        return cls(text, wide=not text.isascii())

    @classmethod
    def read(cls, r: Reader) -> FStr:
        start = r.pos
        n = r.i32()
        if n == 0:
            return cls("", False, r.data[start:r.pos])
        if n > 0:
            body = r.take(n)
            if body[-1] != 0:
                raise ParseError(f"unterminated ANSI FString at 0x{start:x}")
            try:
                text = body[:-1].decode("utf-8")
            except UnicodeDecodeError as exc:
                raise ParseError(
                    f"invalid UTF-8 in FString at 0x{start:x}: {exc}") from exc
            return cls(text, False, r.data[start:r.pos])

        body = r.take(-n * 2)
        if body[-2:] != b"\x00\x00":
            raise ParseError(f"unterminated UTF-16 FString at 0x{start:x}")
        try:
            text = body[:-2].decode("utf-16-le")
        except UnicodeDecodeError as exc:
            raise ParseError(
                f"invalid UTF-16 in FString at 0x{start:x}: {exc}") from exc
        return cls(text, True, r.data[start:r.pos])

    def write(self, w: Writer) -> None:
        if self.raw is not None:
            w.put(self.raw)
            return
        if self.text == "":
            w.i32(0)
        elif not self.wide:
            body = self.text.encode("utf-8") + b"\x00"
            w.i32(len(body))
            w.put(body)
        else:
            body = self.text.encode("utf-16-le") + b"\x00\x00"
            w.i32(-(len(body) // 2))
            w.put(body)

    def __str__(self) -> str:
        return self.text


class Reader:
    def __init__(self, data: bytes, pos: int = 0):
        self.data = data
        self.pos = pos

    def take(self, n: int) -> bytes:
        if n < 0 or self.pos + n > len(self.data):
            raise ParseError(f"read of {n} bytes overruns file at 0x{self.pos:x}")
        out = self.data[self.pos:self.pos + n]
        self.pos += n
        return out

    def u8(self) -> int:
        return self.take(1)[0]

    def u16(self) -> int:
        return struct.unpack("<H", self.take(2))[0]

    def i32(self) -> int:
        return struct.unpack("<i", self.take(4))[0]

    def u32(self) -> int:
        return struct.unpack("<I", self.take(4))[0]

    def guid(self) -> bytes:
        return self.take(16)

    def eof(self) -> bool:
        return self.pos >= len(self.data)


class Writer:
    def __init__(self):
        self.buf = bytearray()

    def put(self, b: bytes) -> None:
        self.buf.extend(b)

    def u8(self, v: int) -> None:
        self.buf.append(v)

    def u16(self, v: int) -> None:
        self.buf.extend(struct.pack("<H", v))

    def i32(self, v: int) -> None:
        self.buf.extend(struct.pack("<i", v))

    def u32(self, v: int) -> None:
        self.buf.extend(struct.pack("<I", v))

    def bytes(self) -> bytes:
        return bytes(self.buf)


@dataclass
class TypeName:
    name: FStr
    params: list[TypeName] = field(default_factory=list)

    @classmethod
    def read(cls, r: Reader) -> TypeName:
        name = FStr.read(r)
        count = r.i32()
        if count < 0 or count > 16:
            raise ParseError(f"implausible type-name param count {count}")
        return cls(name, [cls.read(r) for _ in range(count)])

    def write(self, w: Writer) -> None:
        self.name.write(w)
        w.i32(len(self.params))
        for p in self.params:
            p.write(w)

    @property
    def text(self) -> str:
        if not self.params:
            return self.name.text
        return f"{self.name.text}({','.join(p.text for p in self.params)})"


@dataclass
class TagContainer:
    tags: list[FStr]

    @classmethod
    def read(cls, r: Reader) -> TagContainer:
        count = r.i32()
        if count < 0:
            raise ParseError(f"negative tag count {count}")
        return cls([FStr.read(r) for _ in range(count)])

    def write(self, w: Writer) -> None:
        w.i32(len(self.tags))
        for t in self.tags:
            t.write(w)

    @property
    def names(self) -> list[str]:
        return [t.text for t in self.tags]


@dataclass
class PropertyList:
    props: list[Property]
    terminator: FStr

    @classmethod
    def read(cls, r: Reader) -> PropertyList:
        props: list[Property] = []
        while True:
            mark = r.pos
            name = FStr.read(r)
            if name.text == "None":
                return cls(props, name)
            r.pos = mark
            props.append(Property.read(r))

    def write(self, w: Writer) -> None:
        for p in self.props:
            p.write(w)
        self.terminator.write(w)


@dataclass
class Property:
    name: FStr
    type_name: TypeName
    flags: int
    array_index: int | None
    guid: bytes | None
    value: Any
    offset: int = 0
    orig_size: int = 0

    @property
    def type_text(self) -> str:
        return self.type_name.name.text

    @property
    def struct_type(self) -> str | None:
        if self.type_text != "StructProperty" or not self.type_name.params:
            return None
        return self.type_name.params[0].name.text

    @classmethod
    def read(cls, r: Reader) -> Property:
        offset = r.pos
        name = FStr.read(r)
        type_name = TypeName.read(r)
        size = r.i32()
        if size < 0:
            raise ParseError(f"negative property size {size} at 0x{offset:x}")
        flags = r.u8()

        if flags & ~TagFlags.KNOWN:
            raise UnknownPropertyType(
                f"unknown tag flag bits 0x{flags:02x} on '{name.text}' at 0x{offset:x}"
            )
        if flags & TagFlags.HAS_PROPERTY_EXTENSIONS:
            raise UnknownPropertyType(
                f"property extensions unsupported on '{name.text}' at 0x{offset:x}"
            )
        if flags & TagFlags.SKIPPED_SERIALIZE:
            raise UnknownPropertyType(
                f"skipped-serialize unsupported on '{name.text}' at 0x{offset:x}"
            )

        array_index = r.i32() if flags & TagFlags.HAS_ARRAY_INDEX else None
        guid = r.guid() if flags & TagFlags.HAS_PROPERTY_GUID else None

        value_start = r.pos
        value = cls._read_value(r, name, type_name, flags, size, offset)
        consumed = r.pos - value_start
        if consumed != size:
            raise ParseError(
                f"'{name.text}' ({type_name.text}) at 0x{offset:x}: "
                f"declared size {size}, consumed {consumed}"
            )

        return cls(name, type_name, flags, array_index, guid, value, offset, size)

    @staticmethod
    def _read_value(
        r: Reader, name: FStr, type_name: TypeName, flags: int, size: int, offset: int
    ) -> Any:
        kind = type_name.name.text

        if kind == "BoolProperty":
            if size != 0:
                raise ParseError(f"BoolProperty '{name.text}' has size {size}, expected 0")
            return bool(flags & TagFlags.BOOL_TRUE)

        if kind == "IntProperty":
            if size != 4:
                raise ParseError(f"IntProperty '{name.text}' has size {size}, expected 4")
            return r.i32()

        if kind == "StructProperty":
            if not type_name.params:
                raise ParseError(f"StructProperty '{name.text}' has no struct type")
            struct_type = type_name.params[0].name.text
            if flags & TagFlags.HAS_BINARY_OR_NATIVE_SERIALIZE:
                if struct_type == "GameplayTagContainer":
                    return TagContainer.read(r)
                raise UnknownStructType(
                    f"natively-serialized struct '{struct_type}' "
                    f"('{name.text}' at 0x{offset:x}) has no known layout"
                )
            return PropertyList.read(r)

        if kind == "ArrayProperty":
            inner = type_name.params[0].name.text if type_name.params else ""
            count = r.i32()
            if count < 0:
                raise ParseError(
                    f"ArrayProperty '{name.text}' has negative count {count}"
                )
            if inner == "StructProperty":
                elements = []
                for _ in range(count):
                    elements.append(PropertyList.read(r))
                return elements
            # For all other inner types, read the remaining bytes as raw data.
            remaining = size - 4
            if remaining < 0:
                raise ParseError(
                    f"ArrayProperty '{name.text}' at 0x{offset:x}: "
                    f"size {size} too small for count"
                )
            body = r.take(remaining)
            # Store the count and body together so write() can reproduce them
            return (count, body)

        raise UnknownPropertyType(
            f"'{kind}' (property '{name.text}' at 0x{offset:x}) is not implemented"
        )

    def write(self, w: Writer) -> None:
        vw = Writer()
        kind = self.type_text
        flags = self.flags

        if kind == "BoolProperty":
            flags = (flags | TagFlags.BOOL_TRUE) if self.value else (flags & ~TagFlags.BOOL_TRUE)
        elif kind == "IntProperty":
            vw.i32(self.value)
        elif kind == "StructProperty":
            self.value.write(vw)
        elif kind == "ArrayProperty":
            inner = self.type_name.params[0].name.text if self.type_name.params else ""
            if inner == "StructProperty":
                vw.i32(len(self.value))
                for elem in self.value:
                    elem.write(vw)
            else:
                if isinstance(self.value, tuple) and len(self.value) == 2:
                    count, body = self.value
                    vw.i32(count)
                    vw.put(body)
                else:
                    # Fallback for legacy/malformed data
                    body = self.value if isinstance(self.value, (bytes, bytearray)) else b""
                    vw.put(body)
        else:
            raise UnknownPropertyType(f"cannot serialize '{kind}'")

        body = vw.bytes()
        self.name.write(w)
        self.type_name.write(w)
        w.i32(len(body))
        w.u8(flags)
        if flags & TagFlags.HAS_ARRAY_INDEX:
            w.i32(self.array_index or 0)
        if flags & TagFlags.HAS_PROPERTY_GUID:
            w.put(self.guid or b"\x00" * 16)
        w.put(body)


@dataclass
class Header:
    save_game_file_version: int
    package_file_ue_version: int
    package_file_ue5_version: int | None
    engine_major: int
    engine_minor: int
    engine_patch: int
    engine_changelist: int
    engine_branch: FStr
    custom_version_format: int
    custom_versions: list[tuple[bytes, int]]
    save_game_class_name: FStr

    @classmethod
    def read(cls, r: Reader) -> Header:
        magic = r.take(4)
        if magic != b"GVAS":
            raise ParseError(f"not a GVAS save: magic is {magic!r}")

        save_version = r.i32()
        ue_version = r.i32()
        ue5_version = r.i32() if save_version >= 3 else None

        major, minor, patch = r.u16(), r.u16(), r.u16()
        changelist = r.u32()
        branch = FStr.read(r)

        cv_format = r.i32()
        cv_count = r.i32()
        if cv_count < 0 or cv_count > 4096:
            raise ParseError(f"implausible custom version count {cv_count}")
        versions = [(r.guid(), r.i32()) for _ in range(cv_count)]

        return cls(
            save_version, ue_version, ue5_version,
            major, minor, patch, changelist, branch,
            cv_format, versions, FStr.read(r),
        )

    def write(self, w: Writer) -> None:
        w.put(b"GVAS")
        w.i32(self.save_game_file_version)
        w.i32(self.package_file_ue_version)
        if self.package_file_ue5_version is not None:
            w.i32(self.package_file_ue5_version)
        w.u16(self.engine_major)
        w.u16(self.engine_minor)
        w.u16(self.engine_patch)
        w.u32(self.engine_changelist)
        self.engine_branch.write(w)
        w.i32(self.custom_version_format)
        w.i32(len(self.custom_versions))
        for guid, ver in self.custom_versions:
            w.put(guid)
            w.i32(ver)
        self.save_game_class_name.write(w)

    @property
    def engine_version(self) -> str:
        return f"{self.engine_major}.{self.engine_minor}.{self.engine_patch}"


@dataclass
class SaveFile:
    header: Header
    post_header_byte: int
    root: PropertyList
    trailing: bytes = b""

    @classmethod
    def parse(cls, path: str) -> SaveFile:
        with open(path, "rb") as fh:
            data = fh.read()
        return cls.parse_bytes(data)

    @classmethod
    def parse_bytes(cls, data: bytes) -> SaveFile:
        r = Reader(data)
        header = Header.read(r)
        post_header_byte = r.u8()
        if post_header_byte != 0x00:
            raise ParseError(
                f"post-header byte at 0x{r.pos - 1:x} is 0x{post_header_byte:02x}, "
                "expected 0x00; its meaning is undocumented so refusing to continue"
            )
        root = PropertyList.read(r)
        return cls(header, post_header_byte, root, data[r.pos:])

    def serialize(self) -> bytes:
        w = Writer()
        self.header.write(w)
        w.u8(self.post_header_byte)
        self.root.write(w)
        w.put(self.trailing)
        return w.bytes()

    def walk(self, plist: PropertyList | None = None, path: str = ""):
        plist = self.root if plist is None else plist
        for p in plist.props:
            here = f"{path}.{p.name.text}" if path else p.name.text
            if p.array_index is not None:
                here = f"{here}[{p.array_index}]"
            yield here, p
            if isinstance(p.value, PropertyList):
                yield from self.walk(p.value, here)

    def tag_containers(self) -> dict[str, TagContainer]:
        return {
            path: p.value
            for path, p in self.walk()
            if isinstance(p.value, TagContainer)
        }


def format_report(save: SaveFile) -> str:
    h = save.header
    out: list[str] = []
    out.append("=" * 72)
    out.append("HEADER")
    out.append("=" * 72)
    out.append(f"  magic                    GVAS")
    out.append(f"  SaveGameFileVersion      {h.save_game_file_version}")
    out.append(f"  PackageFileUEVersion     {h.package_file_ue_version}")
    out.append(f"  PackageFileUE5Version    {h.package_file_ue5_version}")
    out.append(f"  EngineVersion            {h.engine_version} (CL {h.engine_changelist})")
    out.append(f"  Branch                   {h.engine_branch.text}")
    out.append(f"  CustomVersionFormat      {h.custom_version_format}")
    out.append(f"  CustomVersions           {len(h.custom_versions)} entries")
    out.append(f"  SaveGameClassName        {h.save_game_class_name.text}")
    out.append("")
    out.append("=" * 72)
    out.append("PROPERTIES")
    out.append("=" * 72)

    def emit(plist: PropertyList, depth: int) -> None:
        pad = "  " * (depth + 1)
        for p in plist.props:
            idx = f"[{p.array_index}]" if p.array_index is not None else ""
            head = (
                f"{pad}0x{p.offset:06x}  {p.name.text}{idx}  "
                f"<{p.type_name.text}>  size={p.orig_size}  "
                f"flags={TagFlags.describe(p.flags)}"
            )
            out.append(head)
            if isinstance(p.value, PropertyList):
                emit(p.value, depth + 1)
            elif isinstance(p.value, TagContainer):
                out.append(f"{pad}  {len(p.value.tags)} tags:")
                for t in p.value.tags:
                    out.append(f"{pad}    {t.text}")
            else:
                out.append(f"{pad}  = {p.value}")

    emit(save.root, 0)
    out.append("")
    out.append("=" * 72)
    out.append("TAG CONTAINERS")
    out.append("=" * 72)
    for path, tc in save.tag_containers().items():
        out.append(f"  {path}: {len(tc.tags)} tags")
    if save.trailing:
        out.append("")
        out.append(
            f"  opaque tail: {len(save.trailing)} bytes "
            f"({save.trailing.hex()}) preserved verbatim"
        )
    return "\n".join(out)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: progress_parser.py <Progress.sav>", file=sys.stderr)
        return 2
    save = SaveFile.parse(argv[1])
    print(format_report(save))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
