# Face memory is user data and learns only on Execute

Face embeddings and crops must not live in git or in the Source folder. Face memory lives in `~/.photohunter/` (user data on this machine). It improves only when a Job Executes: Faces on named Matches are added. Exclude does not teach — blur and “not this person” would get mixed. Alternatives rejected: store in the repo or Source; learn on Rename or Exclude.
