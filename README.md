# msg-peek

A tiny command-line reader for Outlook `.msg` files. It prints the sender, recipient, subject and plain-text body without Outlook, and without installing anything: one Python 3 file, standard library only.

## Usage

```bash
python3 msg_peek.py sample.msg            # headers + body
python3 msg_peek.py sample.msg --body-only
python3 msg_peek.py sample.msg --json     # machine-readable
```

Example output for the bundled `sample.msg` (a made-up test message):

```
From:    Test Sender <sender@example.com>
To:      Test Recipient
Subject: Quarterly zq-test note 83417

Hello,
This is a made-up test message body 83417 for the viewer.
...
```

Exit code is `0` on success and `2` if the file is missing or is not an OLE2 container.

## How it works

A `.msg` file is not a text email like `.eml`. It is a Compound File Binary (OLE2) container, the same format old `.doc` and `.xls` files use, holding MAPI property streams named like `__substg1.0_0037001F` (property `0x0037` = subject, type `001F` = UTF-16 string). `msg_peek.py` reads the container header, the FAT / mini-FAT sector chains and the directory, then decodes the handful of text properties above (UTF-16 and 8-bit variants).

## Tests

```bash
python3 test_msg_peek.py
```

Covers parsing the sample file, the CLI output, `--json`, and rejecting a non-`.msg` file.

## Limits

Plain-text body only (no RTF/HTML body decoding), no attachment extraction (it only lists attachment storages), no encrypted or signed messages, and no addresses for Cc/Bcc beyond the display string.

## Prefer a browser?

If you would rather not use a terminal, the same job runs in a browser tab with no upload: the [MSG File Viewer](https://msgfileopener.com/) at msgfileopener.com parses `.msg` files locally and lets you download attachments one by one.

Licence: MIT.
