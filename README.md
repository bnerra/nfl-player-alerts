nfl-player-alerts

Sends Discord notifications about the NFL players I follow for fantasy football: news articles, injury designation changes, and new injury or practice notes. It checks ESPN every 12 minutes, keeps only my players, remembers what it has already sent, and runs on AWS Lambda with no laptop involved.

How it works
EventBridge Scheduler (every 12 min)
  -> Lambda (Python 3.13)
       poller.py    fetch ESPN NFL news and the ESPN injury report
       models.py    validate articles and injury entries with Pydantic, skip bad ones
       store.py     load followed players from DynamoDB
       matcher.py   news: keep articles tagged with my players, skip roundups
       injuries.py  injuries: compare each player's status and note with what was last sent
       store.py     DynamoDB: what has this user already been sent?
       notifier.py  Discord webhook (URL read from Parameter Store)
  -> CloudWatch alarms -> SNS -> email
File	Job
app.py	Entry point. run() fetches both feeds, processes both, and raises if any alert failed. handler() for Lambda, main() for local runs
poller.py	Fetches ESPN news and injuries, and can save raw responses to data/raw
models.py	Pydantic models, parse_articles() and parse_injuries(), which skip invalid entries
matcher.py	Matches articles to players, decides ALERT / UPDATED / ROUNDUP, sends and records
injuries.py	Compares injury entries with stored state, decides INJURY / STATUS / NOTE, sends and records
store.py	DynamoDB reads and writes: followed players, sent news, injury state
notifier.py	Formats and sends news (📰) and injury (🏥) messages
build.py	Builds build/app.zip with Linux packages for Lambda
migrate_players.py	One-time copy of the old players.json into the follows table
find_players.py	Looks up ESPN IDs by player name
all_players.py	Saves every rostered player's ESPN ID to data/all_players.txt
terraform/	DynamoDB, Lambda, IAM, schedule, alarms
bootstrap/	GitHub OIDC roles for CI (applied once, by hand)
.github/workflows/	PR checks and deploy-on-merge
Alert rules
News
ALERT: an article tags one of my players, tags 5 or fewer players, and hasn't been sent to me before. Sent to Discord.
ROUNDUP: the article tags more than 5 players. Printed in the logs, never sent.
UPDATED: an article I was already sent has a new published date. ESPN reuses IDs for rewritten articles. Printed, not sent.
SEEDED: a --seed run (or {"seed": true} event) records current articles without sending, to avoid a burst of old news after adding a player.
Injuries

ESPN's injury report (/nfl/injuries) lists each player's designation (type.abbreviation: A, Q, D, O, IR, ...) and his latest note. The notes are RotoWire blurbs. ESPN is treated as the source of truth: each alert reports what ESPN said and when.

INJURY: first time a followed player appears on the report with no stored state.
STATUS: his designation code changed, such as Q → O or Q → A (cleared).
NOTE: same designation, newer date. New practice reports and coach comments.
Nothing: same designation and date, or the player isn't on the report. Players drop off the report as old entries age out, so a missing player is ignored and his stored state is left untouched.

A new note is detected by date, not by comparing note text, so wording edits don't trigger alerts.

Delivery

Delivery is at-least-once: the article is recorded only after Discord accepts the message. News and injuries each return a failure count, so one failing doesn't stop the other. If any send failed, the run raises at the end, so Lambda retries and the missed alert goes out on the next attempt. A rare duplicate is preferred over a missed injury alert.

Running locally

Requires Python 3.13 and an AWS SSO profile.

python -m venv .venv
source .venv/Scripts/activate      # Git Bash on Windows
python -m pip install -r requirements.txt
aws sso login --profile pdf-sandbox

.env (not committed):

FOLLOWS_TABLE_NAME=nfl-player-alerts-dev-follows
TABLE_NAME=nfl-player-alerts-dev-sent
INJURY_TABLE_NAME=nfl-player-alerts-dev-injuries
PARAM_PREFIX=/nfl-player-alerts/dev
AWS_DEFAULT_REGION=us-east-2
AWS_PROFILE=pdf-sandbox
python app.py            # fetch, match, send (also saves raw files to data/raw)
python app.py --seed     # record current articles and injuries without sending
python matcher.py        # replay the newest saved file in data/raw
python find_players.py "Bijan Robinson" "Bucky Irving"

Local runs use the same DynamoDB table and Discord webhook as Lambda.

Adding or dropping a player

Followed players live in the nfl-player-alerts-dev-follows table, so changes need no build or deploy. The next run picks them up.

Find the ESPN ID with find_players.py, data/all_players.txt, or the number in the player's ESPN URL.
In the DynamoDB console, open the follows table and choose Create item:
Attribute	Type	Value
user	String	nick
athlete_id	Number	The ESPN ID
name	String	Added with Add new attribute

athlete_id must be a Number to match the table's key. To drop a player, delete his item.

A new player gets one injury alert if he's on the report, and possibly a few recent news articles. To avoid that, run the Lambda once with {"seed": true} after adding him.

Adding a user
Add their players to the follows table under a new user value.
Create a SecureString parameter named /nfl-player-alerts/dev/discord-webhook-<user> in Parameter Store. The Lambda's IAM policy already allows discord-webhook-*.
Infrastructure

Region us-east-2. State lives in the shared S3 state bucket under nfl-player-alerts/dev/terraform.tfstate.

Resource	Purpose
DynamoDB nfl-player-alerts-dev-follows	Followed players. Key: user + athlete_id, plus name
DynamoDB nfl-player-alerts-dev-sent	Sent news articles. Key: user + article_id
DynamoDB nfl-player-alerts-dev-injuries	Last-sent injury status and note_date. Key: user + athlete_id
Lambda nfl-player-alerts-dev	Runs app.handler, zip package
IAM role (Lambda)	Scan (read-only) on the follows table, GetItem/PutItem on the sent and injuries tables, GetParameter on the webhooks, write its own logs
EventBridge schedule	rate(12 minutes), set by var.schedule, with its own role that can only invoke the Lambda
Alarm -errors	3 or more errors in an hour (a run that fails all retries)
Alarm -not-running	Fewer than 1 run in an hour, missing data counts as a problem
SNS topic	Emails alarm and recovery notices

The Discord webhook is created by hand in Parameter Store, not in Terraform, so the secret never lands in state or shell history.

CI/CD

GitHub Actions signs in to AWS with OIDC, so no AWS keys are stored in GitHub.

PR checks (pr.yml): builds the zip, terraform fmt -check, validate, and plan with a read-only role. The plan is posted to the job summary.
Deploy (deploy.yml): on merge to main, builds, plans, applies with the deploy role, then invokes the Lambda once as a smoke test.

GitHub settings: variables AWS_PLAN_ROLE_ARN and AWS_DEPLOY_ROLE_ARN, secret ALERT_EMAIL.

Decisions
Python over TypeScript: to learn Python. Performance is the same for a job that mostly waits on the network.
One Lambda, separate files: fetching and matching stay in separate modules, but run in one process so they don't need S3 to hand off data.
Zip over a container image: no large dependencies like Chromium. Packages are downloaded as Linux builds because pydantic_core contains compiled code.
ESPN injuries over Sleeper and RotoWire RSS: Sleeper asks for at most one call a day and its espn_id is often empty. RotoWire's RSS holds only 5 items, needs a separate ID map, and its blurbs already appear in ESPN's injury report under the same IDs. The RotoWire and Sleeper exploration is kept on its own branch.
Every 12 minutes: fast enough for game-day inactives (about 90 minutes before kickoff) while staying gentle on an unofficial API.
Discord over ntfy: ntfy messages never reached the iPhone lock screen. Discord's did.
ESPN athlete tags over name matching: exact, but only as good as ESPN's tagging.
Known limitations
ESPN's API is unofficial and can change without notice. Pydantic validation makes that fail loudly instead of silently.
Untagged players are missed. An article can name a player in its headline without tagging him.
Practice participation is free text inside the note, not a field.
A news article and an injury note can cover the same event, so some events produce two different messages.
A player who gets two notes between runs only produces an alert for the latest one.
Team defenses can't be followed, since they aren't athletes.
Delivery delay is ESPN's relay time plus up to 12 minutes of polling. In one measured case, ESPN showed a note 6 to 18 minutes after its timestamp.
Players are edited in the DynamoDB console until there's a UI.
Every CI build produces a new zip hash because of file timestamps, so each deploy updates the Lambda even when the code is unchanged.
Intended for personal use. A public service would need licensed data.
Next
Publish time on news alerts, to measure delay
A web UI: an API (list, search, follow, unfollow) with its own role that can write only to the follows table, Cognito login, and a React frontend on Cloudflare Pages
Yahoo roster sync (needs Yahoo API approval, read-only OAuth, and a Yahoo-to-ESPN ID mapping), likely an offseason project
Point-in-time recovery on the follows table
A replay tool that injects failures from saved responses