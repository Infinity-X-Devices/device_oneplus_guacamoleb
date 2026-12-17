#!/usr/bin/env -S PYTHONPATH=../../../tools/extract-utils python3
#
# SPDX-FileCopyrightText: 2024 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

from pathlib import Path

from extract_utils.fixups_blob import (
    blob_fixup,
    blob_fixups_user_type,
)
from extract_utils.fixups_lib import lib_fixups

from extract_utils.main import (
    ExtractUtils,
    ExtractUtilsModule,
)
from extract_utils.utils import file_path_sha1

AUDIO_HAL = 'odm/lib/hw/audio.primary.msmnile.so'

namespace_imports = [
    'vendor/oneplus/sm8150-common',
    'hardware/oplus',
    'vendor/qcom/opensource/display',
]

blob_fixups: blob_fixups_user_type = {
    (
        'odm/lib64/libarcsoft_dualcam_bokeh_api.so',
        'odm/lib64/libarcsoft_dualcam_refocus_left.so',
        'odm/lib64/libarcsoft_dualcam_refocus_preview.so',
        'odm/lib64/libarcsoft_dualcam_refocus_right.so',
    ): blob_fixup()
        .add_needed('libshims_arcsoft_dualcam.so'),
}  # fmt: skip


class GuacamolebModule(ExtractUtilsModule):
    # The source-built HAL is listed for makefile generation only.
    def parse(self, regenerate, section):
        super().parse(regenerate, section)
        self.audio_hal = Path(self.vendor_path, 'proprietary', AUDIO_HAL)
        entries = (
            f for group in self.proprietary_files
            for f in group.file_list.all_files if f.dst == AUDIO_HAL
        )
        entry = next(entries, None)
        if entry is None or not entry.hash:
            raise SystemExit(f'Pin {AUDIO_HAL} in proprietary-files.txt')
        if (not self.audio_hal.is_file()
                or file_path_sha1(self.audio_hal) != entry.hash):
            raise SystemExit(f'Restore the pinned prebuilt at {self.audio_hal}')

    def cleanup(self, skip_firmware=False):
        data = self.audio_hal.read_bytes()
        try:
            super().cleanup(skip_firmware)
        finally:
            self.audio_hal.parent.mkdir(parents=True, exist_ok=True)
            self.audio_hal.write_bytes(data)

    def process_file(self, file, *args, **kwargs):
        if file.dst == AUDIO_HAL:
            return True
        return super().process_file(file, *args, **kwargs)


module = GuacamolebModule(
    'guacamoleb',
    'oneplus',
    namespace_imports=namespace_imports,
    blob_fixups=blob_fixups,
    lib_fixups=lib_fixups,
    add_firmware_proprietary_file=True,
)

if __name__ == '__main__':
    utils = ExtractUtils.device_with_common(
        module, 'sm8150-common', module.vendor
    )
    utils.run()
