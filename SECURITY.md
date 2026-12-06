# Security and responsible use

## MigrateProof runs the code in both JARs

To compare behaviour, MigrateProof loads the old and the new JAR on real JVMs and calls their
methods with generated inputs. Static initialisers and the called methods **execute with your
user's permissions**, including any file, network or database access they perform, once per
input and per JAR.

- Compare only JARs you trust, or run MigrateProof in a disposable container or VM without
  credentials and, ideally, without network access.
- Each method runs in its own JVM with a time limit (`--timeout`) and a 256 MB heap. That
  limits runaway calls but is **not** a security sandbox.

## Lawful use

Use MigrateProof on software you own, open-source software, or software you are authorised to
analyse.

## Reporting a vulnerability

Please open a [private security advisory](https://github.com/shariquefaizi94-beep/migrateproof/security/advisories/new)
rather than a public issue.
