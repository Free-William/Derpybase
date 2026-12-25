# Case R3: review this change
Commit db3a46a7 (one of two competing forks) makes data-io's dlt bridge split landing output per schema version when a source table gains an optional column, so earlier approved mappings stay intact. The diff is in change.patch; the whole tree is in the folder.
