# Lending Desk

A small web app for lending tools between neighbours. Members reserve a tool for a few
days, and the desk refuses reservations that overlap.

## Run it

    pip install -e .
    uvicorn desk.main:app --reload

The web page in `web/` talks to the API on port 8000.
