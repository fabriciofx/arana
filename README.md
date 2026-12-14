# Arana

## Introduction

Arana is an abstraction layer for web scrapers. Currently, Arana abstracts the
Chromium, Firefox and WebKit browsers.

## Features

- An abstraction layer for web scrapers
- An abstraction for browsers (Chromium, Firefox and WebKit)
- An object-oriented API based on composition (decorators)
- Synchronous and asynchronous (`asyncio`) APIs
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
from arana.browser import SyncChromium

browser = SyncChromium()
browser.open()
page = browser.page("https://example.com")
response = page.open()
html = response.html().content()
page.close()
browser.close()
```

To use Firefox or WebKit instead, replace `SyncChromium` with `SyncFirefox` or
`SyncWebkit`.

### Decorators

Behaviors are added by composing objects. For instance, to see the browser
window, log every step and retry opening a page when it fails:

```python
import arana.browser
import arana.page
from arana.browser import SyncChromium, SyncHeaded

browser = arana.browser.SyncLogged(SyncHeaded(SyncChromium()))
browser.open()
page = arana.page.SyncRetry(browser.page("https://example.com"))
response = page.open()
print(response.status())
page.close()
browser.close()
```

### Async

Every class that talks to the browser comes in two flavors in the same module:
the synchronous one, prefixed with `Sync`, and the asynchronous one, prefixed
with `Async`. Use the latter inside an `asyncio` event loop, where the
synchronous API refuses to run, or to drive many pages at the same time:

```python
import asyncio

import arana.page
from arana.browser import AsyncChromium


async def main() -> None:
    browser = AsyncChromium()
    await browser.open()
    pages = await asyncio.gather(
        browser.page("https://example.com"),
        browser.page("https://example.org"),
    )
    responses = await asyncio.gather(
        *(arana.page.AsyncRetry(page).open() for page in pages)
    )
    for response in responses:
        print(response.url(), response.status())
    await browser.close()


asyncio.run(main())
```

## API Reference

Every module defines an interface (an abstract class) and one or more
implementations. Decorators share the name of the interface they wrap, so it
is better to import their modules (`import arana.page`) and use the qualified
names (`arana.page.SyncLogged`, `arana.page.SyncRetry`) to avoid name clashes.

### `arana.browser`

#### `SyncBrowser`

Interface of a web browser.

| Method                   | Description                                     |
|--------------------------|-------------------------------------------------|
| `open(*, headless=True)` | Launch the browser, windowless if `headless`    |
| `close()`                | Close every page created and the browser itself |
| `name()`                 | The browser name                                |
| `page(url)`              | A new `SyncPage` for `url`, not opened yet      |

#### `SyncChromium`, `SyncFirefox` and `SyncWebkit`

Browsers driven by Playwright. They take no parameters.

```python
from arana.browser import SyncFirefox

browser = SyncFirefox()
browser.open(headless=False)
print(browser.name())
browser.close()
```

#### `SyncHeaded`

Decorator that always opens the browser with a visible window, ignoring the
`headless` argument. Useful to watch what a scraper is doing.

| Parameter | Type          | Description         |
|-----------|---------------|---------------------|
| `browser` | `SyncBrowser` | The browser to wrap |

```python
from arana.browser import SyncChromium, SyncHeaded

browser = SyncHeaded(SyncChromium())
browser.open()
browser.close()
```

#### `arana.browser.SyncLogged`

Decorator that logs, with a timestamp, when the browser opens, closes and
creates a page. The pages it creates are wrapped in `arana.page.SyncLogged` with
the same `hours` and `console`.

| Parameter | Type          | Default        | Description                  |
|-----------|---------------|----------------|------------------------------|
| `browser` | `SyncBrowser` |                | The browser to wrap          |
| `hours`   | `int`         | `-3`           | UTC offset of the timestamps |
| `console` | `Console`     | `StdConsole()` | Where messages go            |

```python
import arana.browser
from arana.browser import SyncChromium

browser = arana.browser.SyncLogged(SyncChromium(), hours=1)
browser.open()
browser.close()
```

Output (in `stderr`):

```text
[14:02:11.481920] Opening browser Chromium... done.
[14:02:11.912385] Closing browser Chromium... done.
```

### `arana.page`

#### `SyncPage`

Interface of a web page.

| Method                | Description                                     |
|-----------------------|-------------------------------------------------|
| `url()`               | The page URL                                    |
| `open()`              | Navigate to the URL and return a `SyncResponse` |
| `reload()`            | Reload and return a `SyncResponse`, or `None`   |
| `scroll(random_wait)` | Scroll to the bottom, waiting between steps     |
| `pause()`             | Block until the page is closed (debugging)      |
| `close()`             | Close the page                                  |

#### `SyncPwPage`

Page driven by Playwright. Each page has its own browser context with a random
fingerprint (browser, operating system, user agent, etc.), generated by
[BrowserForge](https://github.com/daijro/browserforge). Usually it is created
by `SyncBrowser.page()` rather than directly.

| Parameter | Type                          | Description          |
|-----------|-------------------------------|----------------------|
| `rocket`  | `playwright.sync_api.Browser` | A Playwright browser |
| `url`     | `str`                         | The page URL         |

```python
from arana.browser import SyncChromium
from arana.rndm import SyncRandomWait

browser = SyncChromium()
browser.open()
page = browser.page("https://example.com")
page.open()
page.scroll(SyncRandomWait(1, 2))
page.close()
browser.close()
```

#### `arana.page.SyncLogged`

Decorator that logs, with a timestamp, when the page opens, reloads, scrolls,
pauses and closes.

| Parameter | Type       | Default        | Description                  |
|-----------|------------|----------------|------------------------------|
| `page`    | `SyncPage` |                | The page to wrap             |
| `hours`   | `int`      | `-3`           | UTC offset of the timestamps |
| `console` | `Console`  | `StdConsole()` | Where messages go            |

```python
import arana.page
from arana.browser import SyncChromium

browser = SyncChromium()
browser.open()
page = arana.page.SyncLogged(browser.page("https://example.com"), hours=0)
page.open()
page.close()
browser.close()
```

#### `arana.page.SyncRetry`

Decorator that, when opening the page raises an exception, waits and reloads
it until it succeeds or the retries run out. In this last case, it returns a
`SyncNotFoundResponse`.

| Parameter     | Type             | Default                | Description     |
|---------------|------------------|------------------------|-----------------|
| `page`        | `SyncPage`       |                        | Page to wrap    |
| `random_wait` | `SyncRandomWait` | `SyncRandomWait(2, 3)` | Wait per retry  |
| `max_retries` | `int`            | `10`                   | Maximum retries |

```python
import arana.page
from arana.browser import SyncChromium
from arana.rndm import SyncRandomWait

browser = SyncChromium()
browser.open()
page = arana.page.SyncRetry(
    browser.page("https://example.com"), SyncRandomWait(5, 15), 3
)
response = page.open()
page.close()
browser.close()
```

### `arana.response`

#### `SyncResponse`

Interface of the response of opening a page.

| Method     | Description                |
|------------|----------------------------|
| `status()` | The HTTP status code       |
| `html()`   | The `SyncHtml` of the page |
| `url()`    | The URL of the page        |

#### `SyncPwResponse`

Response of a page driven by Playwright. Usually it is created by
`SyncPage.open()`.

| Parameter | Type       | Description          |
|-----------|------------|----------------------|
| `status`  | `int`      | The HTTP status code |
| `html`    | `SyncHtml` | The page `SyncHtml`  |
| `url`     | `str`      | The page URL         |

#### `SyncNotFoundResponse`

Response with status `404` and a minimal "Not Found" `SyncPlainHtml`. It is
returned when a page cannot be opened.

| Parameter | Type  | Description  |
|-----------|-------|--------------|
| `url`     | `str` | The page URL |

```python
from arana.response import SyncNotFoundResponse

response = SyncNotFoundResponse("https://example.com/missing")
print(response.status())
```

### `arana.html`

#### `SyncHtml`

Interface of the HTML of a page.

| Method                 | Description                                      |
|------------------------|--------------------------------------------------|
| `element(selector)`    | `SyncElement` matching a CSS or XPath `selector` |
| `by_role(role)`        | `SyncElement` with an ARIA `role`                |
| `by_test_id(test_id)`  | `SyncElement` with this `data-testid`            |
| `content()`            | The HTML source                                  |
| `evaluate(expression)` | Result of a JavaScript `expression`              |
| `frame(selector)`      | `SyncFrame` (iframe) matching `selector`         |

`element()` and `by_role()` also take an optional keyword argument to narrow
the match: `has_text` (text the element contains) and `name` (its accessible
name), respectively.

#### `SyncPwHtml`

HTML of a page driven by Playwright. It is live: it reflects the current
state of the page, including changes made by JavaScript. Usually it is
created by `SyncPage.open()`.

| Parameter | Type                       | Description       |
|-----------|----------------------------|-------------------|
| `pwpg`    | `playwright.sync_api.Page` | A Playwright page |

```python
from arana.browser import SyncChromium

browser = SyncChromium()
browser.open()
page = browser.page("https://example.com")
html = page.open().html()
print(html.element("h1").text())
print(html.evaluate("document.title"))
page.close()
browser.close()
```

#### `SyncPlainHtml`

Static HTML from a string. Only `content()` is supported; the other methods
raise `NotImplementedError`.

| Parameter | Type  | Description     |
|-----------|-------|-----------------|
| `content` | `str` | The HTML source |

```python
from arana.html import SyncPlainHtml

html = SyncPlainHtml("<html><body><p>Hello</p></body></html>")
print(html.content())
```

### `arana.frame`

#### `SyncFrame`

Interface of an iframe inside a page. It has the methods `element()`,
`by_role()` and `by_test_id()`, with the same meaning as in `SyncHtml`.

#### `SyncPwFrame`

Iframe driven by Playwright. Usually it is created by `SyncHtml.frame()`.

| Parameter | Type                               | Description                |
|-----------|------------------------------------|----------------------------|
| `frame`   | `playwright.sync_api.FrameLocator` | A Playwright frame locator |

```python
frame = html.frame("iframe#checkout")
frame.by_role("button", name="Pay").click()
```

### `arana.element`

#### `SyncElement`

Interface of one or more elements of a page.

| Method            | Description                                |
|-------------------|--------------------------------------------|
| `text()`          | Visible text of the first element          |
| `texts()`         | The visible texts of all elements          |
| `visible()`       | Whether the element is visible             |
| `click()`         | Click the element                          |
| `count()`         | How many elements match                    |
| `nth(index)`      | The element at `index` (zero-based)        |
| `attribute(name)` | Attribute `name` value, or `""` if missing |

#### `SyncPwElement`

Element driven by Playwright. Usually it is created by `SyncHtml` or `SyncFrame`.

| Parameter | Type                          | Description          |
|-----------|-------------------------------|----------------------|
| `locator` | `playwright.sync_api.Locator` | A Playwright locator |

```python
links = html.element("a")
for index in range(links.count()):
    print(links.nth(index).attribute("href"))
```

### `arana.content`

#### `SyncContent`

Interface of the data extracted from a page.

| Method             | Description                                          |
|--------------------|------------------------------------------------------|
| `url()`            | The URL the content comes from                       |
| `refine(response)` | A dictionary with the data extracted from `response` |

#### `SyncContentText`

Content with the `SyncHtml` (key `"html"`) and the visible text of the body (key
`"text"`) of a page.

| Parameter | Type  | Description  |
|-----------|-------|--------------|
| `url`     | `str` | The page URL |

```python
from arana.browser import SyncChromium
from arana.content import SyncContentText

url = "https://example.com"
browser = SyncChromium()
browser.open()
page = browser.page(url)
data = SyncContentText(url).refine(page.open())
print(data["text"])
page.close()
browser.close()
```

#### `arana.content.SyncLogged`

Decorator that logs, with a timestamp, when the content is refined.

| Parameter | Type          | Default        | Description                  |
|-----------|---------------|----------------|------------------------------|
| `content` | `SyncContent` |                | The content to wrap          |
| `hours`   | `int`         | `-3`           | UTC offset of the timestamps |
| `console` | `Console`     | `StdConsole()` | Where messages go            |

```python
import arana.content
from arana.content import SyncContentText

content = arana.content.SyncLogged(SyncContentText("https://example.com"), hours=2)
```

#### `arana.content.SyncRetry`

Decorator that, when refining raises an exception, waits, opens the URL again
in a new page of `browser` and refines it, until it succeeds or the retries
run out. In this last case, it returns an empty dictionary.

| Parameter     | Type             | Default                | Description     |
|---------------|------------------|------------------------|-----------------|
| `content`     | `SyncContent`    |                        | Content to wrap |
| `browser`     | `SyncBrowser`    |                        | Reopens pages   |
| `random_wait` | `SyncRandomWait` | `SyncRandomWait(2, 3)` | Wait per retry  |
| `max_retries` | `int`            | `10`                   | Maximum retries |

```python
import arana.content
from arana.content import SyncContentText
from arana.rndm import SyncRandomWait

content = arana.content.SyncRetry(
    SyncContentText("https://example.com"), browser, SyncRandomWait(1, 5), 5
)
data = content.refine(response)
```

### `arana.console`

#### `Console`

Interface of a console.

| Method             | Description                                          |
|--------------------|------------------------------------------------------|
| `print(message)`   | Write `message` to the standard output               |
| `println(message)` | Write `message` and a newline to the standard output |
| `log(message)`     | Write `message` to the error output                  |
| `logln(message)`   | Write `message` and a newline to the error output    |
| `stdout()`         | Everything written to the standard output            |
| `stderr()`         | Everything written to the error output               |

#### `StdConsole`

Console that writes to `sys.stdout` and `sys.stderr`. It takes no parameters
and its `stdout()` and `stderr()` always return `""`.

#### `FakeConsole`

Console that keeps the messages in memory, for tests. It takes no parameters.

```python
import arana.browser
from arana.browser import SyncChromium
from arana.console import FakeConsole

console = FakeConsole()
browser = arana.browser.SyncLogged(SyncChromium(), console=console)
browser.open()
browser.close()
print(console.stderr())
```

### `arana.config`

#### `Config`

Interface of a configuration.

| Method        | Description                                   |
|---------------|-----------------------------------------------|
| `load()`      | The configuration as a dictionary             |
| `save(data)`  | Store the dictionary `data`                   |
| `str(config)` | A textual representation of the configuration |

#### `FileConfig`

Configuration stored as JSON in a file. When no filename is given, it uses
`.aranarc`, relative to the current working directory. The file must exist
before calling `load()`; `save()` creates it or overwrites it.

| Parameter  | Type  | Default      | Description           |
|------------|-------|--------------|-----------------------|
| `filename` | `str` | `".aranarc"` | Path of the JSON file |

```python
from arana.config import FileConfig

config = FileConfig()
config.save({"last_page": 7})
print(config.load()["last_page"])
```

A `.aranarc` file looks like this:

```json
{"last_page": 7}
```

To use another file, pass its path:

```python
from arana.config import FileConfig

config = FileConfig("scraper.json")
config.save({"last_page": 7})
print(config.load()["last_page"])
```

#### `FakeConfig`

Configuration kept in memory, for tests.

| Parameter | Type             | Description      |
|-----------|------------------|------------------|
| `data`    | `dict[str, Any]` | The initial data |

```python
from arana.config import FakeConfig

config = FakeConfig({"last_page": 3})
print(config.load())
```

### `arana.rndm`

#### `RandomInt`

Random integers. It takes no parameters.

| Method               | Description                                           |
|----------------------|-------------------------------------------------------|
| `value(start, end)`  | A random integer between `start` and `end`, inclusive |
| `values(start, end)` | All integers between `start` and `end`, shuffled      |

```python
from arana.rndm import RandomInt

print(RandomInt().value(1, 6))
print(RandomInt().values(1, 6))
```

#### `SyncRandomWait`

A pause of a random number of whole seconds, to make a scraper look human.

| Parameter  | Type  | Default | Description             |
|------------|-------|---------|-------------------------|
| `min_secs` | `int` | `1`     | Minimum seconds to wait |
| `max_secs` | `int` | `10`    | Maximum seconds to wait |

| Method  | Description                                        |
|---------|----------------------------------------------------|
| `run()` | Sleep between `min_secs` and `max_secs`, inclusive |

```python
from arana.rndm import SyncRandomWait

SyncRandomWait(2, 5).run()
```

### Async API

Each asynchronous class mirrors its synchronous twin above, taking the same
parameters with their async counterparts (an `AsyncBrowser` instead of a
`SyncBrowser`, an `AsyncRandomWait` instead of a `SyncRandomWait`). Methods
that talk to the browser are coroutines and must be awaited; the others stay
plain methods, as in Playwright's async API. Console, config and `RandomInt` are
shared by both APIs.

- `arana.browser`: `AsyncBrowser`, implemented by `AsyncChromium`,
  `AsyncFirefox`, `AsyncWebkit`, `AsyncHeaded` and `AsyncLogged`; awaits
  `open`, `close` and `page`
- `arana.page`: `AsyncPage`, implemented by `AsyncPwPage`, `AsyncLogged` and
  `AsyncRetry`; awaits `open`, `pause`, `close`, `reload` and `scroll`
- `arana.page`: `AsyncPages`, implemented by `AsyncFingerprintedPages`; awaits
  `page`
- `arana.response`: `AsyncResponse`, implemented by `AsyncPwResponse` and
  `AsyncNotFoundResponse`; awaits nothing
- `arana.html`: `AsyncHtml`, implemented by `AsyncPwHtml` and
  `AsyncPlainHtml`; awaits `content` and `evaluate`
- `arana.frame`: `AsyncFrame`, implemented by `AsyncPwFrame`; awaits nothing
- `arana.element`: `AsyncElement`, implemented by `AsyncPwElement`; awaits
  `text`, `texts`, `visible`, `click`, `count` and `attribute`
- `arana.content`: `AsyncContent`, implemented by `AsyncContentText`,
  `AsyncLogged` and `AsyncRetry`; awaits `refine`
- `arana.rndm`: `AsyncRandomWait`; awaits `run`

#### `AsyncFingerprintedPages`

Creates every new page in its own browser context, disguised by a fresh random
fingerprint and trusting any HTTPS certificate. `AsyncChromium`,
`AsyncFirefox` and `AsyncWebkit` use it to build their pages, which is why
`AsyncBrowser.page(url)` must be awaited.

| Parameter | Type                           | Description                   |
|-----------|--------------------------------|-------------------------------|
| `rocket`  | `playwright.async_api.Browser` | A launched Playwright browser |

#### `AsyncRandomWait`

Like `SyncRandomWait`, but `await run()` suspends only the current coroutine
instead of blocking the whole event loop.

```python
from arana.rndm import AsyncRandomWait

await AsyncRandomWait(2, 5).run()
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
