# Mislac

[Open Mislac via GitHub Pages](https://official-sinario-saz.github.io/Mislac/). The entry page redirects to [Mislac on Render](https://mislac.onrender.com/). The free PostgreSQL instance expires on January 29, 2027.

## Live messaging

Install the dependencies with `python -m pip install -r requirements.txt`. Set these variables in your environment or a local .env file.

- DATABASE_URL = sqlite:///mislac.db for local use
- SECRET_KEY = a private random value generated with `python -c "import secrets; print(secrets.token_hex(32))"`

Run `python app.py` and visit http://localhost:5000. Register two accounts in separate browser profiles to test direct messages.

For production, the Render Blueprint in render.yaml provisions a Python web service and PostgreSQL database. Select this repository when creating a Blueprint and review the service and database pricing before deployment. Use the web service URL for login and messaging. The app creates its tables on startup.
