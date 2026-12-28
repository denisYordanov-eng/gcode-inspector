# G-code Inspector

A small Django REST API that analyzes G-code programs for 3-axis CNC machines.
Upload a `.gcode`/`.nc` file and get a report: command counts, bounding box,
toolpath length and warnings when the program does not fit the machine's travel.

## Why

I work with CNC machines and wanted to check a program before sending it to
the machine. Tested on a real 3D adaptive program with ~700k lines.

## Features

- Upload and store G-code programs
- Analysis: line count, commands used, bounding box (X/Y/Z), toolpath length (G0/G1)
- Machines with travel limits and a warning for each axis that is exceeded
- Analysis is recalculated when a new file is uploaded
- Paginated list endpoints

## Tech

Python 3.12, Django, Django REST Framework, PostgreSQL, Docker Compose,
GitHub Actions (ruff + tests).

## Run it

```bash
docker compose up
```

The API is at http://localhost:8000/. Run the tests:

```bash
docker compose run --rm web python manage.py test
```

## API

| Method | URL | Description |
|---|---|---|
| POST | `/programs/` | Upload a program (`name`, `file`, optional `machine_id`) |
| GET | `/programs/` | List programs |
| GET | `/programs/{id}/` | Program with its analysis |
| GET | `/programs/{id}/analysis/` | Analysis only |
| POST | `/machines/` | Create a machine (`name`, `x_axis`, `y_axis`, `z_axis`) |

Example:

```bash
curl -X POST http://localhost:8000/programs/ \
  -F "name=square" -F "file=@examples/square.gcode"
```

<paste a short JSON response here>

## Design notes

- `analyze()` is a pure function with no Django imports, so it is easy to test.
- Warnings are computed when the analysis is read, so changing a machine's
  limits never leaves stale data in the database.

## Known limitations

- G2/G3 arcs are not included in the toolpath length
- G91 (relative mode) is not handled
- Commands are counted only when written explicitly; modal moves such as a
  bare `X10` count as movement but not in the command totals
- No time estimate, no authentication

## Next

- Authentication
- Angular frontend: upload form and toolpath preview
