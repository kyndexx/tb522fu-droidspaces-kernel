# TB522FU stock kernel backup and recovery

English · [简体中文](zh-CN/recovery.md) · [Installation](installation.md) · [Test results](compatibility.md)

The stock A/B Recovery image on the tested TB522FU has no kernel of
its own. A damaged `boot` partition can prevent both Recovery and
fastbootd from starting. See the [AOSP recovery layout](https://source.android.com/docs/core/architecture/partitions/generic-boot).

**Do not flash without a verified stock backup and a way to restore it
without a working kernel.**

## Back up the active slot

1. Copy personal files and app data off the tablet. Restoring `boot`
   cannot recover them.
2. Run the [installation checks](installation.md). Record the full
   firmware build, active slot, stock kernel version and root setup.
3. Use a trusted backup method for this tablet to save a **full raw copy**
   of the active slot's stock `boot` partition. Save the matching stock
   `init_boot` and any working patched `init_boot` separately.
   Use only backups from this tablet. The release does not include them.
4. While `boot` is still stock, read the partition a second time.
   Check that the backup is 100,663,296 bytes and that its SHA-256
   matches the independent read.

On Linux, set `STOCK_BOOT` to the **absolute path** of the backup.

```sh
STOCK_BOOT='/absolute/path/to/STOCK_BOOT.img'
wc -c < "$STOCK_BOOT"
sha256sum "$STOCK_BOOT"
```

Save the verified backup and its SHA-256 on the computer. Compare them
with a trusted record for this tablet and firmware or the manufacturer's
files. Two matching reads can both contain a modified kernel. If `boot`
was previously modified, confirm it has been restored to stock.

## Recovery tests

| Mode | Result |
| --- | --- |
| Stock Recovery | With the stock kernel working, the test covered entering Recovery with the hardware buttons and selecting **Enter fastboot**. |
| Qualcomm 9008 (EDL) | The computer read the partition tables and boot partitions, then restarted the tablet into Android. |

The EDL test was read-only. No rollback from the development image was
performed. The release does not include an EDL programmer or emergency
flashing tools.

## Troubleshooting

| Situation | Action |
| --- | --- |
| A write failed, stopped partway through or gave an unclear result | Keep the tablet powered and in its current mode. Save the error privately. Do not retry or force a reboot. |
| Recovery is unavailable, only bootloader fastboot works, or the slot, firmware or partition layout has changed | Stop. Use an independent recovery method verified for this exact tablet in its current state, or seek qualified repair service. |
| Only the kernel changed and fastbootd still works | Restore the original `boot` partition as described below. |

Do not switch slots, wipe data, change `vbmeta`, disable verification
or relock the bootloader to troubleshoot a failed flash.

## Restore the original boot partition

Use the same unlocked tablet. The firmware, active slot and `init_boot`
must be unchanged.

1. From Android, run `adb -d reboot fastboot`. From stock Recovery,
   select **Enter fastboot** if available.
2. Leave `FASTBOOT_DEVICE` and `ANDROID_SERIAL` unset. Run `fastboot devices`
   and confirm that only the target tablet is connected over USB.
3. Replace `SERIAL` with the current fastbootd USB serial. Keep it private.
   Replace `SLOT` with the original lowercase slot letter without the
   underscore.
4. Repeat the [fastbootd checks](installation.md). Confirm the original
   slot, unlocked bootloader, `is-userspace=yes`, product, partition
   layout and `snapshot-update-status=none`. Stop on any mismatch or
   missing result.
5. In the same shell, repeat the `STOCK_BOOT` assignment and checks above.
   Proceed only if both the size and SHA-256 match the original record.

```sh
fastboot -s SERIAL --slot=SLOT flash boot "$STOCK_BOOT"
```

Check the partition name, `OKAY` for both sending and writing, and exit
status 0. An acknowledgement does not replace a full readback.
If the result is unclear, stay in fastbootd and follow the table above.

After a successful write, run `fastboot -s SERIAL reboot`. Verify the
original Android build, active slot, stock kernel version, SELinux state
and access to personal data. Restoring `boot` preserves any previous
root modifications to `init_boot`.

## Firmware updates

OTA updates are untested. An update can switch the active slot or replace
the kernel. Before updating a modified tablet, consult the manufacturer's
stock recovery and update instructions.

Do not reuse this image or old backups across firmware versions. Check
the new build and make fresh backups before trying another kernel.
