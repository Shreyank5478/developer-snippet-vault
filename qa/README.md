# Playwright QA · Developer Snippet Vault

These Chromium checks run the browser, Flask routes and SQLite together. Each scenario starts with a new browser context and a freshly migrated temporary database. The tests generate local accounts and do not contact the hosted app.

## Run from the repository root

```sh
python -m pip install -r requirements.txt -r qa/requirements.txt
python -m playwright install chromium
python -m pytest qa/browser_checks.py -v
```

On a Linux runner, use `python -m playwright install --with-deps chromium`. Set CHROMIUM_PATH only to use an existing Chromium executable.

| Scenario | Expected result |
| --- | --- |
| Edit and reload | One snippet with the new title |
| Cancel changes | Reopening shows the original code |
| Delete | Dismiss keeps the snippet and confirm removes it after reload |
| Sign out | Reload stays signed out with the key field empty |
| Switch accounts | The second account starts with an empty list |
| Mobile at 375 px | HTML appears as literal code with no page overflow |

[Read the tests](browser_checks.py) · [API and CLI tests](../tests/)

The browser checks focus on user-visible outcomes. The API suite separately checks ownership enforcement. Keep recordings and traces private because they can contain generated keys.
