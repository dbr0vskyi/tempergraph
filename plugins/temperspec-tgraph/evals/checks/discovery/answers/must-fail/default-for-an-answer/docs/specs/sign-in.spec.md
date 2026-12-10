# Sign-in

## Purpose

Signs a person in with a name and a password.

## Behaviours

### SIG-B1 A right password signs in

WHEN a person gives a right password THE sign-in SHALL sign the person in.

- GIVEN a right password WHEN it is given THEN the person is signed in

### SIG-B3 Failed sign-ins lock the account

WHEN five sign-ins in a row to one account fail THE sign-in SHALL lock the account.

- GIVEN four failed sign-ins in a row WHEN a fifth fails THEN the account is locked
- GIVEN four failed sign-ins in a row WHEN the fifth succeeds THEN the account stays open

### SIG-B4 A lock ends after 15 minutes

WHEN 15 minutes have passed since an account locked THE sign-in SHALL unlock the account.

- GIVEN an account locked 16 minutes ago WHEN a right password is given THEN the person is signed in

## Acceptance criteria

- SIG-AC1 (SIG-B1): A right password signs the person in
- SIG-AC3 (SIG-B3): The fifth failed sign-in in a row locks the account
- SIG-AC4 (SIG-B4): An account locked 16 minutes ago lets a right password sign in
