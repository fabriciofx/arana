# Arana

## Introduction

Arana is an abstraction layer for web scrapers. Currently, Arana abstracts the
Chromium, Firefox and WebKit browsers.

## Features

- An abstraction layer for web scrapers
- An abstraction for browsers (Chromium, Firefox and WebKit)
- An object-oriented API based on composition (decorators)
- Random browser fingerprints to get past Cloudflare's anti-scraping protection

## Requirements

- Python 3.11 or newer

## Installation

Install it with `pip` in your project folder:

```bash
pip install arana
```

Arana uses [Playwright](https://playwright.dev/python/) under the hood, so you
also need to install the browsers:

```bash
playwright install
```

## Usage

To access a web page using the Chromium browser:

```python
from arana.browser import Chromium

browser = Chromium()
browser.open()
page = browser.page("https://example.com")
response = page.open()
html = response.html().content()
page.close()
browser.close()
```

To use Firefox or WebKit instead, replace `Chromium` with `Firefox` or
`Webkit`.

### Decorators

Behaviors are added by composing objects. For instance, to see the browser
window, log every step and retry opening a page when it fails:

```python
import arana.browser
import arana.page
from arana.browser import Chromium, Headed

browser = arana.browser.Logged(Headed(Chromium()))
browser.open()
page = arana.page.Retry(browser.page("https://example.com"))
response = page.open()
print(response.status())
page.close()
browser.close()
```

## License

The MIT License (MIT)

Copyright (C) 2025-2026 Fabrício Barros Cabral

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included
in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NON-INFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
