# UK flight punctuality data

Monthly UK flight punctuality statistics since January 1995, collected from the UK Civil Aviation Authority (CAA) by an automated daily pipeline. It supplies the [UK Aviation Punctuality Tracker](https://sokolbi.com), a Power BI report by Jakub Sokol.

## How it works

```
CAA website → GitHub Actions (daily) → monthly files → combined files → Power BI
```

Every day the pipeline:

1. looks for new months on the CAA website
2. compares the latest 12 months with the published version and replaces any that CAA has corrected
3. checks the month, the columns and that no rows are incomplete
4. rebuilds the combined files if anything changed

## Files

| Folder | Contents |
|---|---|
| `data/1995-2017-old-layout/` | Original monthly files, 21 columns |
| `data/2018-onwards-new-layout/` | Original monthly files, 26 columns |
| `combined/` | One compressed CSV per layout, with the columns the report uses |
| `scripts/` | `download.py` collects the files, `combine.py` builds the combined ones |

CAA changed its file layout in January 2018. Older files have no cancellations, and they count early flights together with flights up to 15 minutes late.

## Known limitations

- CAA's file for September 2000 is cut off, so that month is incomplete.
- The number of reporting airports changes over time: 10 for most years to 2013, and about 25 since 2014. Compare totals across years with care.

## Source

UK Civil Aviation Authority, [UK flight punctuality statistics](https://www.caa.co.uk/data-and-analysis/uk-aviation-market/flight-punctuality/uk-flight-punctuality-statistics/). This is an independent project and isn't affiliated with the CAA.
