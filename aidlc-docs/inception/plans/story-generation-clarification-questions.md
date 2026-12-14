# Story Generation Clarification Questions

I found one conflict in your answers to story-generation-plan.md.

## Conflict 1: Coarse stories vs scenario count
You chose coarse stories, 6 to 8 in total (Question 3, Other), and "happy path plus every edge case named in the SRS, typically 3 to 5 scenarios" (Question 5, A).

With 6 to 8 stories, each story covers several requirements. For example, "Driver starts and completes a trip safely on retry" has these SRS edge cases:
- expiry day itself
- replay with the same key
- same key with a different body
- missing key
- driver busy
- truck busy
- not the driver's trip
- wrong status

That is 8 or more scenarios, not 3 to 5. The course instructions also say every acceptance criterion and edge case must have at least one test named after it.

### Clarification Question 1
Which should give way?

A) Keep every edge case as its own Given/When/Then scenario, so a coarse story may have 5 to 10 scenarios; each scenario becomes one named test **(recommended: matches the course rule on tests)**

B) Cap each story at 5 scenarios (happy path and the most important edge cases); the remaining edge cases go into the QA checkpoints document as test cases instead

C) Other (please describe after [Answer]: tag below)

[Answer]: B
