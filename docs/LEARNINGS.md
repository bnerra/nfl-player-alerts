Learnings

Problems I ran into while building this, what caused them, and what I'd do differently.

Python

A typo created a folder instead of failing. poller.py saved to Path("date/raw"). Nothing errored, because mkdir created the wrong folder. The failure showed up later in matcher.py as max() iterable argument is empty. When a file is "missing," check the code that wrote it, not just the code reading it.

Relative paths depend on where you run from. Path("data/raw") resolves from the terminal's current folder, not the script's. Using Path(__file__).parent makes every file find its data the same way regardless of where it's started.

Type hints don't check data at runtime. That's true of Python and TypeScript alike. Pydantic does the runtime check. Two follow-ups:

Validating the whole feed at once meant one bad article blocked all 50. Validating each article separately skips the bad one, and only failing every article raises an error.
An optional field can hide a breaking change. If ESPN renamed athleteId, every article would still pass and alerts would quietly stop. A custom validator now requires the ID on athlete tags.

IDs need to match types. ESPN's search returns IDs as strings and the news feed uses numbers. In Python 4047646 == "4047646" is False, so a quoted ID never matches and nothing errors.

Reading a traceback: start at the bottom for what went wrong, then find the lowest line in my own files for where. Skip anything under .venv.

model_validate vs model_validate_json: the first takes a dict, the second takes JSON text. Passing an already-parsed dict to the JSON version fails.

Data

Roundups look like news about my players. Some articles tag 10 to 31 players. In one sample, articles tagged either 1 to 3 players or 10 or more, so a cutoff of 5 separates real news from roundups.

Tags are incomplete. A "Fantasy football buzz" article discussed Trevor Lawrence's concussion but didn't tag him. Matching by ID is precise but misses untagged mentions, which is a reason for a second source.

Article IDs get reused. ESPN keeps rewriting some articles under an old ID with a new published date. Storing published alongside the ID lets the app tell "new" from "updated."

Injury status is a state, not an event. News is sent once per article. Injury designations are always present, so what matters is when they change. The same "what did I last send?" pattern works, keyed by player instead of article.

Cleared players don't disappear. Coming off the report shows up as status A (Active) with a note, not as the player vanishing. Entries age out after a few weeks, so a missing player means "nothing new," not "cleared." Ignoring drop-offs and leaving stored state alone also means a player who briefly blinks out of the feed and returns doesn't trigger a false alert.

Compare the update time, not the text. A note's date is the source's own "this changed" signal. Comparing text would alert on typo fixes and rewording.

IDs can hide in URLs. The injury feed has no athlete ID field; the ID only appears in each player's links. A regex on /id/(\d+)/ pulls it out reliably, which I confirmed across all 800 entries.

Check a second source adds something before integrating it. RotoWire's RSS looked like a faster, cleaner source. Comparing saved files showed ESPN's injury entry IDs are RotoWire's item numbers, with the same blurbs and timestamps. Adding RotoWire would have meant RSS parsing, an ID map, a dedupe table and a second schedule for data I already had.

Free player-ID maps are incomplete. Sleeper's player list has espn_id, rotowire_id and yahoo_id fields, but espn_id was empty for many active players. Name matching needs normalizing suffixes (Sr.), periods (A.J.) and apostrophes, and still needs a human check for shared names.

Decide on a source of truth. ESPN and Yahoo both relay teams' official injury reports and can differ briefly. The app reports what ESPN said and when, and the timestamp on each alert makes that visible.

Label test data. Testing the STATUS path with an edited copy of the feed produced a realistic-looking Q → O message for a player who was still Q. Fake data should be obvious in anything shown to someone else.

Delivery

Mark after send, not before. Marking first means a crash loses the alert silently. Sending first means a crash might send it twice. At-least-once delivery is the better failure, and it's how SQS standard queues behave too.

"I changed something and it started working" isn't proof. An ntfy TLS handshake timeout cleared up around the time I added a trailing slash to the URL. Checking what requests actually sent showed the slash made no difference: it was a temporary network issue. The retry logic is what makes blips like that harmless.

Secrets can leak through error messages. A Discord webhook's token is part of its URL, and requests includes the URL in exception messages. The original FAILED log line would have written the token into CloudWatch. It now logs only the exception type and status code.

One failing source shouldn't block another. Raising as soon as news had a failed send would have skipped injuries for that run. Each part now returns a failure count, and the run raises once at the end.

Timestamps make delay measurable. An injury note updated at 4:39 PM arrived at 5:08 PM, which matched the old 30-minute schedule. With the source time on every alert, I can tell polling delay from slow relaying.

Delay has two parts. CloudWatch showed runs at 5:20 and 5:32 for a note timestamped 5:14. The 5:20 run didn't see it, so ESPN relayed it 6 to 18 minutes late. Total delay is the source's relay time plus the polling interval, and polling faster only shrinks the second part. INIT_START in the logs is a Lambda cold start, which is normal with a gap between runs.

The phone side matters. ntfy delivered messages to the app but never to the iPhone lock screen. Switching to Discord fixed it. Discord also holds back phone notifications while the desktop app is active, so test with it closed.

Lambda and packaging

Windows has no time zone database. ZoneInfo("America/Chicago") needs the tzdata package on Windows.

An empty file reads as bad JSON. JSONDecodeError: Expecting value: line 1 column 1 meant a cache file existed but was empty, so the script skipped the download and failed reading it.

Compiled packages are tied to an OS. pydantic_core ships a .pyd file built for cp313-win_amd64. A zip built on Windows would crash on Lambda's Linux at import. build.py asks pip for manylinux2014_x86_64 wheels instead, and CI builds on Linux anyway.

Keep secrets out of the package. .env doesn't go in the zip. The webhook lives in Parameter Store as a SecureString, created by hand so it never lands in Terraform state or shell history. With the default aws/ssm key, the Lambda role only needs ssm:GetParameter.

A swappable store kept the rest of the code unchanged. Moving from SQLite to DynamoDB only touched store.py, plus deleting db.close(). matcher.py only knew three function names.

Swallowed errors look like success. Catching a failed send meant Lambda reported a successful run. Counting failures and raising at the end lets the other alerts go out and lets Lambda's built-in async retries (two more attempts) resend just the missed ones.

Terraform and AWS

Copying a backend block means changing its key. Reusing the PDF project's state key would have made Terraform plan to replace that project. Each project gets its own key in the shared bucket.

Terraform only reads the current folder. "No configuration files" meant I was in the wrong directory.

SSO login isn't enough by itself. "No valid credential sources found" meant AWS_PROFILE wasn't set in that terminal. Python picks it up from .env, but Terraform doesn't read .env.

plan doesn't validate ARNs. A missing colon in an SSM ARN passed plan and failed at apply with MalformedPolicyDocument: The policy failed legacy parsing. Terraform sees a string; AWS checks it. The error pointed at the policy resource, not the bad line.

Only declare key attributes on a DynamoDB table. Declaring non-key attributes in Terraform causes a plan that never settles.

An error alarm can't detect silence. With treat_missing_data = "notBreaching", a Lambda that never runs looks healthy. A second alarm on Invocations with missing data treated as breaching catches a stopped schedule.

Move data before switching code to it. Moving players into DynamoDB took three steps: a PR for the table and permissions, a local script to copy the data, then a PR to read from the table. In any other order, the Lambda reads an empty table.

An empty list should be an error. load_players() raises if the follows table is empty, so a mistake triggers the errors alarm instead of quietly sending nothing.

DynamoDB numbers come back as Decimal. Converting athlete_id with int() keeps dict lookups and comparisons working.

Only keys are part of a DynamoDB table's schema. The console's Create item screen only shows user and athlete_id; other attributes like name are added per item. Terraform should declare only the keys.

Delete the file a database replaces. Keeping players.json "as a backup" would invite editing it out of habit with no effect. Git history and the table are the backup.

CI/CD

One GitHub OIDC provider per account. The PDF project already created it, so this repo looks it up with a data block and only creates its own roles. The trust policy pins this repo by its numeric owner and repo IDs.

Ignored files don't exist in CI. build/ is in .gitignore, so the workflows build the zip before Terraform reads it.

Zip timestamps change the hash. A fresh checkout and install give every file a new timestamp, so the Lambda shows as changed on every deploy even with identical code. A reproducible build with fixed timestamps would fix it.