"""Compare selected build settings from two or more local ARM64 .config files."""
import argparse
import re
from pathlib import Path

KEYS = (
    'ARM64_4K_PAGES', 'HZ', 'PREEMPT', 'PREEMPT_VOLUNTARY', 'PREEMPT_DYNAMIC',
    'SCHED_BORE', 'SCHED_CLASS_EXT', 'FUNCTION_TRACER', 'TRANSPARENT_HUGEPAGE',
    'TRANSPARENT_HUGEPAGE_ALWAYS', 'CC_IS_CLANG', 'LTO_CLANG_FULL', 'LTO_NONE',
    'HARDENED_USERCOPY', 'STACKPROTECTOR_STRONG', 'ARM64_BTI', 'SCSI_UFS_MEDIATEK',
)


def read_config(path):
    cfg = {}
    for line in path.read_text().splitlines():
        if match := re.fullmatch(r'CONFIG_(\w+)=(.*)', line):
            cfg[match[1]] = match[2]
        elif match := re.fullmatch(r'# CONFIG_(\w+) is not set', line):
            cfg[match[1]] = 'n'
    if cfg.get('ARM64') != 'y' or 'HZ' not in cfg:
        raise ValueError(f'{path} must be a complete ARM64 kernel config')
    return cfg


def comparison(paths):
    configs = [read_config(path) for path in paths]
    headers = ['Build option', *[p.name.replace('|', r'\|') for p in paths]]
    yield '| ' + ' | '.join(headers) + ' |'
    yield '| ' + ' | '.join(['---'] * len(headers)) + ' |'
    for key in KEYS:
        cells = [f'`CONFIG_{key}`', *[cfg.get(key, '—') for cfg in configs]]
        yield '| ' + ' | '.join(cells) + ' |'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('configs', type=Path, nargs='+')
    args = parser.parse_args()
    if len(args.configs) < 2:
        parser.error('provide at least two config files')
    try:
        print('\n'.join(comparison(args.configs)))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
