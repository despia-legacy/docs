# Maintain the Lovable guides

The public sections in docs.json define the SDK reference pages. The Lovable library links to those pages for exact code and uses their descriptions and current videos. Add a task and an observable result in lovable-tasks.txt for each visible Native Features page. For an integration in another section use its full path. The file order determines the library order.

Run `python3 scripts/lovable.py` from the repository root with Python 3.9 or later. Review the diff, run `python3 scripts/lovable.py --check`, then use `mint validate` and `mint broken-links`. Preserve existing public URLs through the aliases in the generator. Check the source guide and the task together when behavior changes.

Edit the onboarding, connection, ownership and comparison pages directly. Verify comparison claims against Lovable’s mobile, connector and publishing instructions before changing them.
