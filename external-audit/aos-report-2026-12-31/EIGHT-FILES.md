# The eight files the report is about

They are NOT copied into this folder. Eight files with the report's eight names were put on a branch on 2026-10-27. That branch was
never merged, and main doesn't hold them.

```text
branch   claude/aos-constraint-chain-corpus, head b7d5417f55f92885f0c0b6514e08a1f24a7d8666 on 2027-01-01
commit   3b4ef3e536ef596f5e4deca433018b7562f7b7ca
twice    each file stands there two times with the same bytes: at the path below, and under
         ai-reading-corpus/sources/aos/simulators-drop/
024/025  the report says 024aoswritelatency. Under simulators-drop/ it has that name. At its path below it is 025,
         because main already holds another case with number 024. Same bytes, other filename
```

Are these the same files the report's author worked from? YES, by bytes and sha256, all eight. The last two columns are
the author's, filled 2027-01-01. The author's library also holds an earlier aos-vector-beam.json of 3928 bytes; row 4 is the later one.

| | file | bytes, October | sha256, October | bytes, author | sha256, author |
|---|---|---|---|---|---|
| 1 | `category-weld/welds/optical_switching_speed.json` | 2733 | `26e8a435cc65f5310f3cbfeeb67ac5b71cf4917716075a1872223a81b78a8ad6` | 2733 | `26e8a435cc65f5310f3cbfeeb67ac5b71cf4917716075a1872223a81b78a8ad6` |
| 2 | `category-weld/welds/deterministic_switching.json` | 3287 | `f9934004f2b4d698445faef7c6ae4b5c742f8b5047e0c99ce9030a10040013e5` | 3287 | `f9934004f2b4d698445faef7c6ae4b5c742f8b5047e0c99ce9030a10040013e5` |
| 3 | `presented-binary/cases/aos-thickness-ceiling.json` | 3316 | `6f00422cb5b305ddb5df1652bb21a3623b769eda321123544c82fa3955178b19` | 3316 | `6f00422cb5b305ddb5df1652bb21a3623b769eda321123544c82fa3955178b19` |
| 4 | `constraint-assembly/cases/aos-vector-beam.json` | 4908 | `895250fc0f18cacab7d959c8185329a5bd34f07f819f2325189714ad80041efa` | 4908 | `895250fc0f18cacab7d959c8185329a5bd34f07f819f2325189714ad80041efa` |
| 5 | `constraint-assembly/cases/granular-reptation.json` | 5411 | `b9ea99f34cdd1929dbde7e6c308192f8ddceeb0394df468f6c8cf053ac64cc0b` | 5411 | `b9ea99f34cdd1929dbde7e6c308192f8ddceeb0394df468f6c8cf053ac64cc0b` |
| 6 | `constraint-assembly/cases/ife-amplifier-scaling.json` | 5535 | `d841ab02dd1684b60cf6af95eb778e8a75af4fad5689fb2b75651af72376197e` | 5535 | `d841ab02dd1684b60cf6af95eb778e8a75af4fad5689fb2b75651af72376197e` |
| 7 | `uninstrumented/cases/025aoswritelatency.md` | 4491 | `f762275ab7c74f72c00da961e2ccb99bc7fac547b589bb9dbd8e2d7ffc7070b8` | 4491 | `f762275ab7c74f72c00da961e2ccb99bc7fac547b589bb9dbd8e2d7ffc7070b8` |
| 8 | `scope-bound-shapes/aos_topology_scope.py` | 2664 | `ec4d4825c222e91a86ef81e374c36f8077cde63cb3a381d075d2472a79773bc4` | 2664 | `ec4d4825c222e91a86ef81e374c36f8077cde63cb3a381d075d2472a79773bc4` |

Filled 2027-01-01 by the report's author: all eight author copies match the October bytes and sha256 above. The author's files were hashed in the author's working copy; the October branch was not touched.
