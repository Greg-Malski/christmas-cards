# Christmas Cards deployment

This is the local Christmas Cards application from SparkRocketLab, with a small deployment patch so the Flask server can bind to the Docker network instead of only loopback.

The app has no built-in authentication. It is intended for local use, so NPM should keep this host restricted to the local network.

Persistent database: `./data/cards.db`.
