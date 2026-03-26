# Trade-offs and Design Decisions

## 1. Database choice: MongoDB instead of SQL

### Why I chose MongoDB
The source data looked semi-structured and inconsistent. MongoDB allowed me to ingest records quickly without needing to fully redesign the schema up front.

### Benefit
- flexible storage
- easy exact lookup
- easier handling of sparse records

### Trade-off
- less rigid enforcement than SQL
- more responsibility on the application layer to keep fields consistent

## 2. Preserve source fields instead of over-cleaning

### Why I chose this
Some values were clearly messy, but I did not have enough business context to rewrite them safely.

### Benefit
- source truth is preserved
- less risk of introducing wrong assumptions

### Trade-off
- retrieval logic had to compensate for inconsistency
- query-time normalization became necessary

## 3. Hybrid retrieval instead of pure vector retrieval

### Why I chose this
Pure semantic retrieval did not reliably handle exact names or IDs.

### Benefit
- exact entity lookup improved significantly
- semantic retrieval still helped for broad questions

### Trade-off
- more moving parts
- more logic to maintain and test

## 4. Query-time normalization instead of storage-time normalization

### Why I chose this
Certain normalizations were obviously safe, such as `WI` and `Wisconsin`, but many others were ambiguous.

### Benefit
- improved retrieval without changing the raw data

### Trade-off
- not all dirty values could be handled confidently
- some weird source values still remain unresolved

## 5. Simple answer schema instead of rich nested result objects

### Why I chose this
The assignment required an API answer with supporting inspection IDs. I chose the smallest response that satisfied the requirement.

### Benefit
- cleaner implementation
- easier to demo
- lower risk of late-stage bugs

### Trade-off
- final output is less structured than it could be
- some consumers may prefer a richer JSON format

## 6. Small retrieval limit instead of larger context windows

### Why I chose this
Sending too many records into the prompt increases token usage and can dilute answer focus.

### Benefit
- faster responses
- lower token usage
- better focused answers

### Trade-off
- broad summary questions are not exhaustive
- some answers are based on top matches rather than full coverage

## 7. Submission stability instead of dependency cleanup

### Why I chose this
The project was working. Migrating deprecated SDKs just before submission could easily break it.

### Benefit
- stable final version
- lower submission risk

### Trade-off
- non-blocking warnings remain
- cleanup is deferred to a later version

## 8. Prompt simplicity instead of elaborate prompt engineering

### Why I chose this
The more complicated the prompt became, the more unstable or inconsistent the output formatting got.

### Benefit
- easier parsing
- easier debugging
- more predictable output

### Trade-off
- answers are a bit less polished
- less stylistic control over the generated response
