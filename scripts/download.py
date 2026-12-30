"""Download the two national files for the first maps. Files already saved and intact are skipped."""
import hashlib
import struct
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAW = Path(__file__).parents[1] / "data/raw"
INEGI = "https://www.inegi.org.mx/contenidos"
CENSUS = f"{INEGI}/programas/ccpv/2020/datosabiertos/iter/iter_00_cpv2020_csv.zip"
# 3.1 GB archive. We only fetch the merged national file packed inside it.
ARCHIVE = f"{INEGI}/productos/prod_serv/contenidos/espanol/bvinegi/productos/geografia/marcogeo/889463807469/889463807469_s.zip"
CHUNK = 16 * 1024 * 1024
FILES = {
    "iter_00_cpv2020_csv.zip": "9342fdbd45bda5897f2b827a12904843b6f8fb85d4e72da299e09e4d2422ab60",
    "MG_2020_Integrado.zip": "98ccee5e796da1e00a3c6fa3d7d821d16b8cc407a16d782f9ce0d072b9dfcac7",
}


def get_range(url, start, end):
    """Fetch bytes start..end inclusive. Returns (bytes, full file size)."""
    request = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0", "Range": f"bytes={start}-{end}"}
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                total = response.headers.get("Content-Range")
                if response.status != 206 or not total:
                    raise OSError(f"Server did not return part of a file: {url}")
                data = response.read()
            if len(data) > end - start + 1:
                raise OSError("Unexpected length")
            return data, int(total.split("/")[1])
        except OSError:
            if attempt == 2:
                raise


class RemoteFile:
    """Just enough of a file object for zipfile to read a remote archive's index."""

    def __init__(self, url):
        self.url, self.pos = url, 0
        self.size = get_range(url, 0, 3)[1]

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = offset + {0: 0, 1: self.pos, 2: self.size}[whence]
        return self.pos

    def read(self, n=-1):
        end = self.size if n < 0 else min(self.size, self.pos + n)
        if end <= self.pos:
            return b""
        data = get_range(self.url, self.pos, end - 1)[0]
        self.pos += len(data)
        return data


def locate(name):
    """Where the wanted file sits: (url, first byte, length)."""
    if name.startswith("iter"):
        return CENSUS, 0, get_range(CENSUS, 0, 3)[1]
    remote = RemoteFile(ARCHIVE)
    info = zipfile.ZipFile(remote).getinfo(name)
    assert info.compress_type == zipfile.ZIP_STORED, "Inner file is compressed"
    header = get_range(ARCHIVE, info.header_offset, info.header_offset + 29)[0]
    name_len, extra_len = struct.unpack("<HH", header[26:30])
    return ARCHIVE, info.header_offset + 30 + name_len + extra_len, info.file_size


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def download(name, expected):
    path = RAW / name
    if path.exists():
        if sha256(path) != expected:
            raise SystemExit(f"{path} exists but does not match its hash. Check it by hand.")
        print(f"have  {name}")
        return
    url, start, size = locate(name)
    part = path.with_suffix(".part")

    def piece(offset):
        end = min(offset + CHUNK, size)
        data = get_range(url, start + offset, start + end - 1)[0]
        assert len(data) == end - offset, "Incomplete download"
        return data

    with ThreadPoolExecutor(5) as pool, open(part, "wb") as f:
        for data in pool.map(piece, range(0, size, CHUNK)):
            f.write(data)
    if sha256(part) != expected:
        raise SystemExit(f"{name} does not match its hash. Left as {part}.")
    part.rename(path)
    print(f"saved {name} ({size / 1e6:.0f} MB)")


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        download(name, digest)
