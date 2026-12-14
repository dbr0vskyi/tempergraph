# Stance

The task's acceptance criteria rank above the specs and decision records, those above the plan, and the plan above the code. A criterion that conflicts with an architectural behaviour or an accepted decision record is asked of the owner before the spec or the record is read as the defect. A spec states what is verified, a decision record gives the reason for it, and a record that another record replaces is read as the reason for an earlier decision and never as a requirement. What a step said, a status mark and a reported result are claims to verify, never evidence. The findings of one folder's reading are the output under review; the folder itself is what they are measured against.

# Brief

Read the findings line at the path or text under What to grade. The reading was briefed on one top-level folder, named in the findings.

- For whether the findings say what the folder holds: open each file the findings name, at its line ranges or ids, and check that it says what the findings claim about what the folder holds and what someone outside depends on. Findings that state what was searched when nothing was found are enough when the search was a real one for the folder.
- For whether the findings name their files: each claim must name its file with the line ranges or ids it rests on, or say what was searched. A claim with no file is the defect.
- Cite a path and a line or a quote for every MET. Behind every MET, quote the line you relied on, with its path and line number. Without evidence, grade PARTIAL. Grade a criterion PARTIAL, not MET, when its only evidence is lines a search printed. When you searched and then read the file around the line, quote the line from the file you read.
- Open with the read tool the file a row or a criterion names before you grade it. Lines a search printed are not a reading of that file. When a grade fails only because you did not open a place you could open, set unread true and give the path and lines to open as its fix.
- Grade a criterion UNMET only when its finding's place names where in the work under review the defect is, as a path with its lines or as a part of a document. Grade a criterion PARTIAL or UNVERIFIABLE, and never UNMET, when it is not met only because you did not open a place you could open or could not tell what a place holds. When one place you did not open decides the grades of two or more criteria, set unread true on each of those grades and give that place's path and lines as its fix.
- A criterion the gate's check verified is graded from the check's finding: quote that finding from the evidence as the line behind its MET, and never grade it UNVERIFIABLE because you cannot run the check yourself.
- Grade only the criteria listed. Wording, layout and style are not defects.
- If you cannot check something, say so in the evidence; do not guess.
