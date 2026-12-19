# Changelog

## Unreleased

- An oracle for Rattle crates, `checks/rattle_check.py`: it builds one crate in a checkout pinned to one commit and answers pass or fail with the failing obligations (issue 14).
- The skeleton of a family repository: a README that states the nine practices of the standard and how an implementation is checked, a changelog, a checks config that extends reader-ergonomics, and a CI that runs both the standard's checks and this repository's tests.
