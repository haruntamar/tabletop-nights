# Evidence for the Milestone 3 report

Output of PostgreSQL and of the Flask application, from a freshly seeded database. The report
(`docs/milestones/BBF302E_Milestone3_ASLANLAR.docx`) quotes these files in the sections named by their numbers.

| File | Made from | Report section |
|---|---|---|
| `2.3-structure.txt` | `2.3-structure.sql` in `psql`: `\dt` and `\d` of all 13 tables, the trigger function, the extension | 2.3, 3.1 |
| `3.3-constraints.txt` | `3.3-constraints.sql` in `psql`: 22 statements that each break one constraint, in one transaction that is rolled back | 3.3 |
| `4.3-data.txt` | `4.3-data.sql` in `psql`: rows per table, 12 rules of the sample data, one game night with every row that refers to it | 4.1, 4.3 |
| `6.3-flask-server.txt` | `flask run`: the development server answering four requests with data from the database | 6.3 |
| `7.3-flask-flow.txt` | Flask's test client: seven flows with the view function, every SQL statement each request ran, the answer and the effect in the tables | 6.3, 7.3 |

## Making them again

Start the **Screenshots** workflow from the Actions tab on your branch, with "Write the report evidence" and
"Commit the results" ticked (untick "Take the screenshots" to keep the pictures as they are). It seeds a new
database, runs `python scripts/report_evidence.py` and commits the `.txt` files to the branch.

Locally, on a database you can seed again (the Flask part writes on purpose):

```powershell
python db/seed.py
python scripts/report_evidence.py
```

The `.sql` files also run on their own, for example `psql "$DATABASE_URL" -X -a -f docs/milestone3/evidence/3.3-constraints.sql`.
