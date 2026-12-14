"""Build a source-only archive from an explicit, reviewed list."""

from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from zhihutext import __version__


ROOT = Path(__file__).resolve().parent
SOURCES = (
    '.gitattributes', '.gitignore', 'README.md', 'CHANGELOG.md', 'config.example.json',
    'start.cmd', 'package_source.py', 'zhihutext/__init__.py', 'zhihutext/reader.html',
    'zhihutext/__main__.py', 'zhihutext/cli.py', 'zhihutext/core.py',
    'zhihutext/edge.ps1', 'zhihutext/zhihu.py', 'tests/test_cli.py', 'tests/test_library.py', 'tests/test_zhihu.py',
)


def build():
    output = ROOT / 'dist'
    output.mkdir(exist_ok=True)
    if output.resolve() != output:
        raise ValueError('dist 必须是项目内的普通目录。')
    name = f'ZhihuTextKit-{__version__}'
    files = {}
    for relative in SOURCES:
        source = ROOT / relative
        if source.resolve() != source or not source.is_file():
            raise ValueError(f'缺失文件或检测到重定向：{relative}')
        text = source.read_text(encoding='utf-8')
        if relative.endswith('.cmd'):
            text = text.replace('\n', '\r\n')
        files[name + '/' + relative] = text.encode('utf-8')
    target = output / (name + '-source.zip')
    with ZipFile(target, 'x') as archive:
        for entry, data in files.items():
            archive.writestr(ZipInfo(entry), data, compress_type=ZIP_DEFLATED)
    with ZipFile(target) as archive:
        if archive.namelist() != list(files) or any(archive.read(key) != data for key, data in files.items()):
            raise OSError('源码包校验不通过。')
    print(f'{len(files)} files · {target}')
    print('SHA-256:', sha256(target.read_bytes()).hexdigest())


if __name__ == '__main__':
    build()
