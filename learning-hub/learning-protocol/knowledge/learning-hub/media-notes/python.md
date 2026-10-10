# How does a loop build a total?

Status: authored supplemental teaching note; not official syllabus coverage or independent factual certification.

Python for iterates list elements in order. Assignment evaluates RHS before rebinding LHS. total=0;for number in [2,3]:total=total+number yields2 then5. Unindented print(total) runs after loop once, output5. Practice[4,1] yields4 then5 output5. Emptylist yields noiterations output0. Common mistake: resetting total inside loop loses accumulated value. Canonical code is retained in lesson pedagogical metadata with exact newlines/indentation.

Examples are invented for explanation. Watching media does not record an assessment or mastery. Practice answers belong here for tutor review, not in the final practice scene.
