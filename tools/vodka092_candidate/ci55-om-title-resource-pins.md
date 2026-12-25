# CI55: title texture lifetime for deferred OM recording

- The captured RTV/DSV records contain raw title object addresses. Pin the actual live texture through the registry before dereferencing, retaining/deduplicating ownership through deferred fixed-state replay. Retain old pins until deferred mesh draws have flushed and the new records have been captured. Release obsolete pins at a new OM bind/reset/segment.
- Refuse a record whose title object is no longer live. Native geometry validation and descriptor creation now use one exact retained host copy, not a second separately resolved texture. This guards title-resource lifetime during recording; it is not a new descriptor-generation/ABA guarantee.
- Added a native-runtime isolated fixture: registered real title object survives an owner's release while the OM pin exists, duplicate/null records do not add pins, final release makes a stale address unresolvable. The fixture is typechecked locally; native execution and hardware tests are pending CI.
- Base 9fdabc2046b421104cd87237f941b8348d04d327; output e788ada699a35ff662c9b03977a52cbdb4f4c4ec. No issue-cause/stability/FPS claim.
