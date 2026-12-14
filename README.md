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
from arana.sync.navigator import Sync
from arana.sync.engine import Chromium

session = Sync(Chromium()).session()
page = session.page("https://example.com")
response = page.open()
html = response.html().content()
page.close()
session.close()
```

To use Firefox or WebKit instead, replace the `Chromium` engine with `Firefox`
or `Webkit`.

### Decorators

Behaviors are added by composing objects. For instance, to see the browser
window, log every step and retry opening a page when it fails:

```python
import arana.sync.page
from arana.sync.engine import Chromium
from arana.sync.navigator import Headed, Instrumented, Sync

session = Instrumented(Headed(Sync(Chromium()))).session()
page = arana.sync.page.Retried(session.page("https://example.com"))
response = page.open()
print(response.status())
page.close()
session.close()
```

### Async

Arana has two packages with the same modules: `arana.sync` and `arana.aio`. The
package tells which flavor a class is (`arana.sync.page.Retried`,
`arana.aio.page.Retried`), except for the browser itself, which is
`arana.sync.navigator.Sync` in one and `arana.aio.navigator.Async` in the other.
Use `arana.aio` inside an `asyncio` event loop, where the synchronous API
refuses to run, or to drive many pages at the same time:

```python
import asyncio

import arana.aio.page
from arana.aio.navigator import Async
from arana.aio.engine import Chromium


async def main() -> None:
    session = await Async(Chromium()).session()
    pages = await asyncio.gather(
        session.page("https://example.com"),
        session.page("https://example.org"),
    )
    responses = await asyncio.gather(
        *(arana.aio.page.Retried(page).open() for page in pages)
    )
    for response in responses:
        print(response.url(), response.status())
    await session.close()


asyncio.run(main())
```

## API Reference

Every module of `arana.sync` and `arana.aio` defines an interface (an abstract
class) and one or more implementations, except `arana.sync.wait` and
`arana.aio.wait`, which only hold `RandomWait`. `Logged` and `Retried` decorate
both pages and contents, so it is better to import their modules
(`import arana.sync.page`) and use the qualified names
(`arana.sync.page.Retried`, `arana.sync.content.Retried`) to avoid name
clashes. The modules `arana.console`, `arana.config`, `arana.rndm` and
`arana.timestamp` are shared by both packages.

### `arana.sync.navigator`

#### `Navigator`

Interface of a web browser ready to be launched. Asking it for a session
launches the browser and returns a `Session`, from which pages are created.

| Method                      | Description                                  |
|-----------------------------|----------------------------------------------|
| `session(*, headless=True)` | Launch the browser, windowless if `headless` |
| `name()`                    | The browser name                             |

#### `Sync`

Browser driven by Playwright, running on the given engine.

| Parameter | Type     | Description                                    |
|-----------|----------|------------------------------------------------|
| `engine`  | `Engine` | The engine to launch, from `arana.sync.engine` |

```python
from arana.sync.navigator import Sync
from arana.sync.engine import Firefox

navigator = Sync(Firefox())
print(navigator.name())
session = navigator.session(headless=False)
session.close()
```

#### `Headed`

Decorator that always launches the browser with a visible window, ignoring the
`headless` argument. Useful to watch what a scraper is doing.

| Parameter | Type        | Description         |
|-----------|-------------|---------------------|
| `browser` | `Navigator` | The browser to wrap |

```python
from arana.sync.navigator import Headed, Sync
from arana.sync.engine import Chromium

session = Headed(Sync(Chromium())).session()
session.close()
```

#### `Instrumented`

Decorator that logs, with a timestamp, when the browser launches. The session
it returns is wrapped in `arana.sync.session.Traced`, with the same `timestamp`
and `console`, so page creation and closing are logged too.

| Parameter   | Type        | Default              | Description         |
|-------------|-------------|----------------------|---------------------|
| `browser`   | `Navigator` |                      | The browser to wrap |
| `timestamp` | `Timestamp` | `ZonedTimestamp(-3)` | Start of each line  |
| `console`   | `Console`   | `StdConsole()`       | Where messages go   |

```python
from arana.sync.engine import Chromium
from arana.sync.navigator import Instrumented, Sync
from arana.timestamp import ZonedTimestamp

session = Instrumented(Sync(Chromium()), ZonedTimestamp(1)).session()
session.close()
```

Output (in `stderr`):

```text
[14:02:11.481920] Opening browser Chromium... done.
[14:02:11.912385] Closing browser Chromium... done.
```

### `arana.sync.session`

#### `Session`

Interface of an opened browser, returned by `Navigator.session()`.

| Method      | Description                                   |
|-------------|-----------------------------------------------|
| `page(url)` | A new `Page` for `url`, not opened yet        |
| `close()`   | Close the browser, with every page it created |

#### `PlaywrightSession`

Session over a browser launched by Playwright, creating its pages through the
given `Pages`. Usually it is created by `Navigator.session()`, with
`FingerprintedPages`, rather than directly.

| Parameter    | Type                             | Description        |
|--------------|----------------------------------|--------------------|
| `playwright` | `playwright.sync_api.Playwright` | Its Playwright     |
| `browser`    | `playwright.sync_api.Browser`    | A launched browser |
| `pages`      | `Pages`                          | Creates its pages  |

#### `Traced`

Decorator that logs, with a timestamp, when a page is created and when the
session closes. The pages it creates are wrapped in `arana.sync.page.Logged`
with the same `timestamp` and `console`. `Instrumented` wraps its sessions in
it.

| Parameter   | Type        | Default              | Description             |
|-------------|-------------|----------------------|-------------------------|
| `session`   | `Session`   |                      | The session to wrap     |
| `name`      | `str`       |                      | The browser name to log |
| `timestamp` | `Timestamp` | `ZonedTimestamp(-3)` | Start of each line      |
| `console`   | `Console`   | `StdConsole()`       | Where messages go       |

### `arana.sync.engine`

#### `Engine`

Interface of the engine a browser runs on.

| Method                             | Description                             |
|------------------------------------|-----------------------------------------|
| `browser(playwright, *, headless)` | Launch a Playwright browser of its kind |
| `name()`                           | The engine name                         |

#### `Chromium`, `Firefox` and `Webkit`

The engines behind Google Chrome and Microsoft Edge, Mozilla Firefox and Apple
Safari. They take no parameters and are meant to be given to `Sync`.

### `arana.sync.page`

#### `Page`

Interface of a web page.

| Method                | Description                                 |
|-----------------------|---------------------------------------------|
| `url()`               | The page URL                                |
| `open()`              | Navigate to the URL and return a `Response` |
| `reload()`            | Reload and return a `Response`, or `None`   |
| `scroll(random_wait)` | Scroll to the bottom, waiting between steps |
| `pause()`             | Block until the page is closed (debugging)  |
| `close()`             | Close the page                              |

#### `PlaywrightPage`

Page driven by Playwright, living in its own browser context, so closing it
also discards its cookies and storage. Usually it is created by
`Session.page()`, through `arana.sync.pages.FingerprintedPages`, rather than
directly.

| Parameter    | Type                                 | Description         |
|--------------|--------------------------------------|---------------------|
| `context`    | `playwright.sync_api.BrowserContext` | Its browser context |
| `pwpg`       | `playwright.sync_api.Page`           | The Playwright page |
| `url`        | `str`                                | The page URL        |
| `random_int` | `RandomInt`                          | Picks scroll steps  |

By default, `random_int` is `RandomInt()`.

```python
from arana.sync.navigator import Sync
from arana.sync.engine import Chromium
from arana.sync.wait import RandomWait

session = Sync(Chromium()).session()
page = session.page("https://example.com")
page.open()
page.scroll(RandomWait(1, 2))
page.close()
session.close()
```

#### `arana.sync.page.Logged`

Decorator that logs, with a timestamp, when the page opens, reloads, scrolls,
pauses and closes.

| Parameter   | Type        | Default              | Description        |
|-------------|-------------|----------------------|--------------------|
| `page`      | `Page`      |                      | The page to wrap   |
| `timestamp` | `Timestamp` | `ZonedTimestamp(-3)` | Start of each line |
| `console`   | `Console`   | `StdConsole()`       | Where messages go  |

```python
import arana.sync.page
from arana.sync.engine import Chromium
from arana.sync.navigator import Sync
from arana.timestamp import ZonedTimestamp

session = Sync(Chromium()).session()
page = arana.sync.page.Logged(
    session.page("https://example.com"), ZonedTimestamp(0)
)
page.open()
page.close()
session.close()
```

#### `arana.sync.page.Retried`

Decorator that, when opening the page raises an exception, waits and opens it
again until it succeeds or the retries run out. In this last case, it returns a
`NotFoundResponse`.

| Parameter     | Type         | Default            | Description     |
|---------------|--------------|--------------------|-----------------|
| `page`        | `Page`       |                    | Page to wrap    |
| `random_wait` | `RandomWait` | `RandomWait(2, 3)` | Wait per retry  |
| `max_retries` | `int`        | `10`               | Maximum retries |

```python
import arana.sync.page
from arana.sync.navigator import Sync
from arana.sync.engine import Chromium
from arana.sync.wait import RandomWait

session = Sync(Chromium()).session()
page = arana.sync.page.Retried(
    session.page("https://example.com"), RandomWait(5, 15), 3
)
response = page.open()
page.close()
session.close()
```

### `arana.sync.pages`

#### `Pages`

Interface of a source of new pages.

| Method      | Description                            |
|-------------|----------------------------------------|
| `page(url)` | A new `Page` for `url`, not opened yet |

#### `FingerprintedPages`

Creates every new page in its own browser context, with a random fingerprint
(browser, operating system, user agent, etc.) generated by
[BrowserForge](https://github.com/daijro/browserforge), trusting any HTTPS
certificate. `arana.sync.navigator.Sync` gives it to every session it opens.

By default, the fingerprints imitate Chrome, Firefox, Safari or Edge on
Windows, macOS or Linux. To imitate something else, give it another
`FingerprintGenerator`:

| Parameter      | Type                          | Description        |
|----------------|-------------------------------|--------------------|
| `browser`      | `playwright.sync_api.Browser` | A launched browser |
| `fingerprints` | `FingerprintGenerator`        | Fingerprint source |

```python
from browserforge.fingerprints import FingerprintGenerator
from playwright.sync_api import sync_playwright

from arana.sync.engine import Chromium
from arana.sync.pages import FingerprintedPages

playwright = sync_playwright().start()
browser = Chromium().browser(playwright, headless=True)
pages = FingerprintedPages(
    browser, FingerprintGenerator(browser="firefox", os="linux")
)
page = pages.page("https://example.com")
page.open()
browser.close()
playwright.stop()
```

### `arana.sync.response`

#### `Response`

Interface of the response of opening a page.

| Method     | Description            |
|------------|------------------------|
| `status()` | The HTTP status code   |
| `html()`   | The `Html` of the page |
| `url()`    | The URL of the page    |

#### `PlaywrightResponse`

Response of a page driven by Playwright. Usually it is created by
`Page.open()`.

| Parameter | Type   | Description          |
|-----------|--------|----------------------|
| `status`  | `int`  | The HTTP status code |
| `html`    | `Html` | The page `Html`      |
| `url`     | `str`  | The page URL         |

#### `NotFoundResponse`

Response with status `404` and a minimal "Not Found" `PlainHtml`. It is
returned when a page cannot be opened.

| Parameter | Type  | Description  |
|-----------|-------|--------------|
| `url`     | `str` | The page URL |

```python
from arana.sync.response import NotFoundResponse

response = NotFoundResponse("https://example.com/missing")
print(response.status())
```

### `arana.sync.html`

#### `Html`

Interface of the HTML of a page.

| Method                 | Description                                  |
|------------------------|----------------------------------------------|
| `element(selector)`    | `Element` matching a CSS or XPath `selector` |
| `by_role(role)`        | `Element` with an ARIA `role`                |
| `by_test_id(test_id)`  | `Element` with this `data-testid`            |
| `content()`            | The HTML source                              |
| `evaluate(expression)` | Result of a JavaScript `expression`          |
| `frame(selector)`      | `Frame` (iframe) matching `selector`         |

`element()` and `by_role()` also take an optional keyword argument to narrow
the match: `has_text` (text the element contains) and `name` (its accessible
name), respectively.

#### `PlaywrightHtml`

HTML of a page driven by Playwright. It is live: it reflects the current
state of the page, including changes made by JavaScript. Usually it is
created by `Page.open()`.

| Parameter | Type                       | Description       |
|-----------|----------------------------|-------------------|
| `pwpg`    | `playwright.sync_api.Page` | A Playwright page |

```python
from arana.sync.navigator import Sync
from arana.sync.engine import Chromium

session = Sync(Chromium()).session()
page = session.page("https://example.com")
html = page.open().html()
print(html.element("p").text())
print(html.evaluate("document.title"))
page.close()
session.close()
```

#### `PlainHtml`

Static HTML from a string. Only `content()` is supported; the other methods
raise `NotImplementedError`.

| Parameter | Type  | Description     |
|-----------|-------|-----------------|
| `content` | `str` | The HTML source |

```python
from arana.sync.html import PlainHtml

html = PlainHtml("<html><body><p>Hello</p></body></html>")
print(html.content())
```

### `arana.sync.frame`

#### `Frame`

Interface of an iframe inside a page. It has the methods `element()`,
`by_role()` and `by_test_id()`, with the same meaning as in `Html`.

#### `PlaywrightFrame`

Iframe driven by Playwright. Usually it is created by `Html.frame()`.

| Parameter | Type                               | Description                |
|-----------|------------------------------------|----------------------------|
| `frame`   | `playwright.sync_api.FrameLocator` | A Playwright frame locator |

```python
frame = html.frame("iframe#checkout")
frame.by_role("button", name="Pay").click()
```

### `arana.sync.element`

#### `Element`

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

#### `PlaywrightElement`

Element driven by Playwright. Usually it is created by `Html` or `Frame`.

| Parameter | Type                          | Description          |
|-----------|-------------------------------|----------------------|
| `locator` | `playwright.sync_api.Locator` | A Playwright locator |

```python
links = html.element("a")
for index in range(links.count()):
    print(links.nth(index).attribute("href"))
```

### `arana.sync.content`

#### `Content`

Interface of the data extracted from a page.

| Method             | Description                                          |
|--------------------|------------------------------------------------------|
| `url()`            | The URL the content comes from                       |
| `refine(response)` | A dictionary with the data extracted from `response` |

#### `ContentText`

Content with the `Html` (key `"html"`) and the visible text of the body (key
`"text"`) of a page.

| Parameter | Type  | Description  |
|-----------|-------|--------------|
| `url`     | `str` | The page URL |

```python
from arana.sync.navigator import Sync
from arana.sync.engine import Chromium
from arana.sync.content import ContentText

url = "https://example.com"
session = Sync(Chromium()).session()
page = session.page(url)
data = ContentText(url).refine(page.open())
print(data["text"])
page.close()
session.close()
```

#### `arana.sync.content.Logged`

Decorator that logs, with a timestamp, when the content is refined.

| Parameter   | Type        | Default              | Description         |
|-------------|-------------|----------------------|---------------------|
| `content`   | `Content`   |                      | The content to wrap |
| `timestamp` | `Timestamp` | `ZonedTimestamp(-3)` | Start of each line  |
| `console`   | `Console`   | `StdConsole()`       | Where messages go   |

```python
import arana.sync.content
from arana.sync.content import ContentText
from arana.timestamp import ZonedTimestamp

content = arana.sync.content.Logged(
    ContentText("https://example.com"), ZonedTimestamp(2)
)
```

#### `arana.sync.content.Retried`

Decorator that, when refining raises an exception, waits, opens the URL again
in a new page of `browser` and refines it, until it succeeds or the retries
run out. A new page that does not answer 200 counts as a failed retry. When the
retries run out, it returns an empty dictionary.

| Parameter     | Type         | Default            | Description     |
|---------------|--------------|--------------------|-----------------|
| `content`     | `Content`    |                    | Content to wrap |
| `session`     | `Session`    |                    | Reopens pages   |
| `random_wait` | `RandomWait` | `RandomWait(2, 3)` | Wait per retry  |
| `max_retries` | `int`        | `10`               | Maximum retries |

```python
import arana.sync.content
from arana.sync.content import ContentText
from arana.sync.wait import RandomWait

content = arana.sync.content.Retried(
    ContentText("https://example.com"), session, RandomWait(1, 5), 5
)
data = content.refine(response)
```

### `arana.sync.wait`

#### `RandomWait`

A pause of a random number of whole seconds, to make a scraper look human.

| Parameter  | Type  | Default | Description             |
|------------|-------|---------|-------------------------|
| `min_secs` | `int` | `1`     | Minimum seconds to wait |
| `max_secs` | `int` | `10`    | Maximum seconds to wait |

| Method  | Description                                        |
|---------|----------------------------------------------------|
| `run()` | Sleep between `min_secs` and `max_secs`, inclusive |

```python
from arana.sync.wait import RandomWait

RandomWait(2, 5).run()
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
from arana.console import FakeConsole
from arana.sync.engine import Chromium
from arana.sync.navigator import Instrumented, Sync

console = FakeConsole()
session = Instrumented(Sync(Chromium()), console=console).session()
session.close()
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

Configuration stored as JSON in a file. When no path is given, it uses
`.aranarc`, relative to the current working directory. The file must exist
before calling `load()`; `save()` creates it or overwrites it.

| Parameter | Type   | Default            | Description           |
|-----------|--------|--------------------|-----------------------|
| `path`    | `Path` | `Path(".aranarc")` | Path of the JSON file |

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
from pathlib import Path

from arana.config import FileConfig

config = FileConfig(Path("scraper.json"))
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

### `arana.timestamp`

#### `Timestamp`

Interface of the time written at the start of a log line.

| Method   | Description                           |
|----------|---------------------------------------|
| `text()` | The time, as text to prefix a message |

#### `ZonedTimestamp`

The current time in a fixed UTC offset, down to the microsecond, as
`HH:MM:SS.ffffff`, read each time `text()` is called. Every log decorator
(`Logged`, `Traced` and `Instrumented`) uses `ZonedTimestamp(-3)` by default.

| Parameter | Type  | Description                  |
|-----------|-------|------------------------------|
| `hours`   | `int` | UTC offset of the timestamps |

```python
from arana.timestamp import ZonedTimestamp

print(ZonedTimestamp(-3).text())
```

#### `FakeTimestamp`

A timestamp whose text never changes, for tests that check exactly what a log
line starts with.

| Parameter | Type  | Description         |
|-----------|-------|---------------------|
| `text`    | `str` | The text it returns |

```python
from arana.console import FakeConsole
from arana.sync.engine import Chromium
from arana.sync.navigator import Instrumented, Sync
from arana.timestamp import FakeTimestamp

console = FakeConsole()
session = Instrumented(
    Sync(Chromium()), FakeTimestamp("12:00:00.000000"), console
).session()
session.close()
print(console.stderr())
```

### Async API

Each class of `arana.aio` mirrors its synchronous twin above, with the same name
(`Async` for `Sync`) and the same parameters, taking async counterparts where
needed (an `arana.aio.navigator.Navigator` instead of an
`arana.sync.navigator.Navigator`, an `arana.aio.wait.RandomWait` instead of an
`arana.sync.wait.RandomWait`). Methods that talk to the browser are coroutines
and must be awaited; the others stay plain methods, as in Playwright's async
API.

- `arana.aio.navigator`: `Navigator`, implemented by `Async`, `Headed` and
  `Instrumented`; awaits `session`
- `arana.aio.session`: `Session`, implemented by `PlaywrightSession` and `Traced`;
  awaits `page` and `close`
- `arana.aio.engine`: `Engine`, implemented by `Chromium`, `Firefox` and
  `Webkit`; awaits `browser`
- `arana.aio.page`: `Page`, implemented by `PlaywrightPage`, `Logged` and `Retried`;
  awaits `open`, `pause`, `close`, `reload` and `scroll`
- `arana.aio.pages`: `Pages`, implemented by `FingerprintedPages`; awaits `page`
- `arana.aio.response`: `Response`, implemented by `PlaywrightResponse` and
  `NotFoundResponse`; awaits nothing
- `arana.aio.html`: `Html`, implemented by `PlaywrightHtml` and `PlainHtml`; awaits
  `content` and `evaluate`
- `arana.aio.frame`: `Frame`, implemented by `PlaywrightFrame`; awaits nothing
- `arana.aio.element`: `Element`, implemented by `PlaywrightElement`; awaits `text`,
  `texts`, `visible`, `click`, `count` and `attribute`
- `arana.aio.content`: `Content`, implemented by `ContentText`, `Logged` and
  `Retried`; awaits `refine`
- `arana.aio.wait`: `RandomWait`; awaits `run`

#### `arana.aio.pages.FingerprintedPages`

Like `arana.sync.pages.FingerprintedPages`, but its `page(url)` must be
awaited. `arana.aio.navigator.Async` gives it to every session it opens, which is
why `Session.page(url)` must be awaited too.

| Parameter      | Type                           | Description        |
|----------------|--------------------------------|--------------------|
| `browser`      | `playwright.async_api.Browser` | A launched browser |
| `fingerprints` | `FingerprintGenerator`         | Fingerprint source |

#### `arana.aio.wait.RandomWait`

Like `arana.sync.wait.RandomWait`, but `await run()` suspends only the current
coroutine instead of blocking the whole event loop.

```python
from arana.aio.wait import RandomWait

await RandomWait(2, 5).run()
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
