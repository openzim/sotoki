Sotoki
======

`Sotoki` (*Stack Overflow to Kiwix*) is an
[openZIM](https://github.com/openzim) scraper to create offline
versions of [Stack Exchange](https://stackexchange.com) websites such
as [Stack Overflow](https://stackoverflow.com/).

It is based on Stack Exchange's Data Dumps hosted by [The Internet
Archive](https://archive.org/download/stackexchange/).

[![CodeFactor](https://www.codefactor.io/repository/github/openzim/sotoki/badge)](https://www.codefactor.io/repository/github/openzim/sotoki)
[![Docker](https://ghcr-badge.egpl.dev/openzim/sotoki/latest_tag?label=docker)](https://ghcr.io/openzim/sotoki)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![PyPI version shields.io](https://img.shields.io/pypi/v/sotoki.svg)](https://pypi.org/project/sotoki/)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/sotoki.svg)](https://pypi.org/project/sotoki)

## Usage

`Sotoki` works off a dump of a StackExchange website, as regularly created by StackExchange team. You must provide
a `--mirror` to use to download this dump and the `--domain` you want to scrape.

For instance, to download Sports StackExchange website as of August 2024 and based on dump hosted on archive.org,
you have to use `--mirror https://archive.org/download/stackexchange_20240829 --domain sports.stackexchange.com`.
Value of mirror is hence continuously updated as new dumps are published by StackExchange team.

Other CLI parameters are mandatory:
- `--title`: ZIM title, must be less than 30 chars. E.g. `Gardening and Landscaping`
- `--description`: ZIM description, must be less than 80 chars

### Docker

```bash
docker run -v my_dir:/output ghcr.io/openzim/sotoki sotoki --help
```

### Installation

`sotoki` is a Python3 software. If you are not using the
[Docker](https://ghcr.io/openzim/sotoki/) image, you are advised to use it in a
virtual environment to avoid installing software dependencies on your
system.

```sh
python3 -m venv ./env  # creates a virtual python environment in ./env folder
./env/bin/pip install -U pip  # upgrade pip (package manager). recommended
./env/bin/pip install -U sotoki  # install/upgrade sotoki inside virtualenv

# direct access to in-virtualenv sotoki binary, without shell-attachment
./env/bin/sotoki --help
# alias or link it for convenience
sudo ln -s $(pwd)/env/bin/sotoki /usr/local/bin/

# alternatively, attach virtualenv to shell
source env/bin/activate
sotoki --help
deactivate  # unloads virtualenv from shell
```

## Developers

Anybody is welcome to improve the Sotoki.

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup instructions, code style guidelines, and changelog requirements.

## Users

You don't have to make your own ZIM files of Stack Exchange's Web
sites. Updated ZIM files are built on a regular basis for all
of them. Look at https://library.kiwix.org/?category=stack_exchange
to download them.

### Select questions by tag

Add `--question-tags "python,c++"` to include questions tagged with either
`python` or `c++`, along with their answers and comments. Use exact tag names.
Only selected tags appear in the archive. Combine with `--without-unanswered`
to require an answer as well. Unknown or unused tags stop the build.

The full source dump is still downloaded and scanned. Use a separate build
directory, Redis database and output name for each selection. The existing
`--tags` option sets ZIM metadata and does not select questions.
