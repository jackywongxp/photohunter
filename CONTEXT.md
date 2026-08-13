# Photohunter

A local app that discovers people in a folder of photos so you can select who to keep. One Job per Source. Face memory lives on this machine and can improve over Jobs. A Job can Resume after quit if Source is unchanged.

## Language

**Photohunter**:
The product. You select Persons; Matches are Copied, unmatched Photos are Moved to Archive, Excluded Photos are Moved to Bad.
_Avoid_: Luca Photo Finder, photo hunter, keeper (as a product word)

**Job**:
One run against one Source, from choosing the folder through Execute and Undo of that Execute. The same Source may be used for another Job later. If you quit after Scan, the Job can Resume.
_Avoid_: session, scan (as the whole run), sort

**Person**:
A discovered someone: in v1, one cluster of Faces treated as one selectable identity. The user types the name (Luca is an example, not a built-in). Rename is a label, not a merge. Two Persons may have the same name. Face memory can auto-label a Person on a later Scan.
_Avoid_: cluster (in the UI), identity, profile

**Rename**:
The user types a display name for a Person. It does not join two Persons and does not change which Photos Match.
_Avoid_: merge, tag, identity

**Face memory**:
A named Person’s representative Face(s) kept as user data on this machine. A later Scan uses it to auto-label Persons. It improves when a Job Executes: Faces on Matches for a named Person are added. Exclude does not teach. Local only. Not in Source. Not in the Photohunter repo. Not in the cloud.
_Avoid_: gallery, profile database, people album (this is still a Job, not a library)

**Resume**:
Open a Job that was Scanned (and maybe reviewed) but not finished, and get Persons, names, selection, and Excludes back. Only if Source has not changed. If Source changed, Scan again; Face memory still applies.
_Avoid_: restore, reload, continue (as a second name)

**Face**:
One detected face inside a Photo.
_Avoid_: detection, embedding, crop (those are not the domain object)

**Photo**:
One image file in the Source. This is what you keep or move. Faces on it are evidence, not the thing copied.
_Avoid_: picture, image, file (except when meaning bytes on disk during copy/move)

**Source**:
The folder the Job reads. After Execute, originals of Matches still live here. Unmatched and Excluded Photos have been Moved out.
_Avoid_: input, library, dump

**Copy**:
Duplicate a Match into Destination. The original Photo stays in Source.
_Avoid_: move (for Matches), export, save

**Scan**:
The Job phase that finds Faces and Persons. It does not Copy or Move Photos.
_Avoid_: process, index, ingest (as the UI word)

**Execute**:
The Job phase that Copies Matches, Moves unmatched Photos to Archive, and Moves Excluded Photos to Bad. Destination may sit inside Source. Execute does not Copy or Move a Photo that already lives under Destination, Archive, or Bad.
_Avoid_: commit, run, process, confirm (Confirm is only permission to Execute)

**Skip**:
A Copy or Move that is not performed because the target path already exists. Never overwrite. The Job records it.
_Avoid_: replace, overwrite, fail the whole Execute

**Undo**:
Reverse the last successful Execute only: remove this Job's Copies from Destination, Move Archive and Bad Photos back to Source. Does not undo Scan or review.
_Avoid_: revert, rollback, undelete

**Destination**:
The folder Matches are Copied to.
_Avoid_: dest, output, keepers folder

**Archive**:
The folder unmatched Photos are Moved to, beside Source (default `_archive`), so you can review them later. Not trash. Not Bad. The next Scan skips Archive.
_Avoid_: trash, junk, rejected

**Move**:
Take a Photo out of Source and put it in Archive or Bad. Undo of a Job moves those files back.
_Avoid_: archive (as a verb), delete, copy (for unmatched or Excluded)

**Unknown**:
Leftover Faces that did not become a Person. Not something you select. Not a Person. A Photo whose Faces are only Unknown (or that has no Face) is unmatched.
_Avoid_: treating Unknown as a selectable Person, noise bucket as a second domain object

**Match**:
A Photo that contains at least one selected Person and has not been Excluded. Matches are Copied to Destination. Selecting two Persons means Match if the Photo contains either (OR), not both (AND).
_Avoid_: keeper, selected photo, hit

**Exclude**:
Take a Photo out of Matches. That Photo is Moved to Bad, not to Archive, and not left in Source.
_Avoid_: reject, delete, unmatch (as the UI word). Not the same as Skip.

**Bad**:
The folder Excluded Photos are Moved to, beside Source (default `_bad`). These looked like Matches and you still do not want them in Destination. The next Scan skips Bad.
_Avoid_: mixing Bad with Archive, trash, rejected pile (as a second name)
