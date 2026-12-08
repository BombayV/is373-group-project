"""Trusted operator actions. No public import endpoint."""
import argparse
import json
import app

parser = argparse.ArgumentParser()
parser.add_argument('command', choices=['init','import','draft'])
args = parser.parse_args()
if args.command == 'init':
    app.initialize()
    print(json.dumps({'schema': 'ready'}))
elif args.command == 'import':
    print(json.dumps(app.import_sources()))
else:
    guide = app.create_draft('Prepare a practical checklist for an IS373 student deciding whether an AI-prepared study guide is ready to publish.', 'AI setup — unreviewed')
    print(json.dumps({'id': guide['id'], 'title': guide['title'], 'state': guide['state']}))
