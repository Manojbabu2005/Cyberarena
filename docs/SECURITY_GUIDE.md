# Security guide

How CyberArena is protected, and why. What was tested, what was found and what is
still open is in [SECURITY_REVIEW](SECURITY_REVIEW.md); it decides whether something
counts as proven, not this text.

## 1. Beginner: three questions

1. **Who are you?** Authentication: password, then a token with every request.
2. **May you do this?** Authorisation: the role *and* whether the object is yours.
3. **Is the input harmless?** Validation: only expected fields, types and lengths.

The browser belongs to the user, so it can send anything. All three questions are
answered in Flask. The checks in React only help honest people.

## 2. Intermediate: attack and defence

| Attack | What it means | Defence here |
| ------ | ------------- | ------------ |
| SQL injection | Input becomes part of a database command | SQLAlchemy sends values separately |
| XSS | Input becomes a script in another user's browser | React escapes text; Markdown without HTML; Content Security Policy |
| CSRF | Another website uses your cookie | Cookie only for `/auth`, `SameSite=Strict`, extra header |
| Password guessing | Trying many passwords | Slow hashing (scrypt), limits per address and per account |
| Finding accounts | "This address is not registered" | Same answer and similar time for both cases |
| Token theft | Using a copied token | 15 minutes validity; rotating refresh token, reuse ends the session |
| Raising your own role | Sending `"role": "admin"` | Unknown fields are refused; roles come from the database |
| IDOR | Changing the number in the address | The owner is checked; 404 for others |
| Dangerous upload | A script named `photo.png` | The type is detected from the content; random names, size limit |
| Cheating | Reading the flag or quiz answers | Only hashes are stored; answers are sent after submission |
| Collecting points twice | Repeating a correct answer | Unique ledger entry in the database |
| Escaping from a lab | Attacking the host | No capabilities, no internet, read-only, limits; still see section 3 |
| Overload | Very many requests or labs | Limits per IP, per user and for the whole platform |

Code: `backend/app/security/`, `backend/app/services/token_service.py`,
`backend/app/services/file_service.py`, `backend/app/labs/docker_runtime.py`.

## 3. Advanced: threat model

| Attacker | Wants | Stopped by | Remaining risk |
| -------- | ----- | ---------- | -------------- |
| Visitor | Private data, spam | Login on every non-public route, limits | Contact form spam from many addresses |
| Student | Other people's labs, points, admin rights | Ownership checks, ledger, roles in the database | Unknown kernel bug in Docker |
| Instructor | Publishing without review, other courses | Review workflow, ownership | May see progress of own learners (intended) |
| Thief of a laptop | An open session | Session list, 12 hours or 14 days | Until the owner logs out the device |
| Person with database access | Passwords, flags | Hashes | Names and e-mail addresses are readable |

**Containers share the kernel of the computer.** That is acceptable for a class on
one laptop, not for unknown people on the internet. Production therefore starts
with labs switched off.

**Personal data:** name, e-mail, IP address in sessions and the audit log, learning
history, contact messages. Admins can delete contact messages and deactivate
accounts. Deleting an account and exporting own data are not built; a public
service would need both by law in many countries.

## 4. Secrets

* They live in `.env`, which git ignores. `.env.example` has only placeholders.
* If a secret was ever committed, replace it. Deleting the file does not remove it from the history.
* New keys log everybody out; that is the emergency brake if a key leaks.

## 5. If something happens

1. Stop the backend. Keep the logs and make a backup before repairing anything.
2. Admin → Reports → Audit log: who did what, when, from which address.
3. Deactivate the account; its tokens stop working at once.
4. Replace `SECRET_KEY` and `JWT_SECRET_KEY` if the server itself was affected.
5. Write a test that shows the hole, then close it.

## 6. Interview questions

1. *Hashing or encryption?* A hash cannot be reversed; passwords are only compared.
2. *Why salt?* Equal passwords get different hashes, so prepared tables are useless.
3. *Why does a JWT need a version number here?* A signed token stays valid until it expires; the number in the database cancels it.
4. *Is Docker a security boundary?* A useful layer, but the kernel is shared.
5. *What is defence in depth?* If one layer fails, the next one still holds. Example: Markdown filter and Content Security Policy.

## 7. Exercises (only on your own installation)

1. Log in as a student and call an admin address with your token. Explain the answer.
2. Put `<script>alert(1)</script>` in a contact message and read it as admin.
3. In a lab, try `ping 1.1.1.1`, `mount` and `touch /etc/x`. Which layer stops each?
