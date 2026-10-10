# How much data is in a tiny RGB image?

Status: authored supplemental teaching note; not official syllabus coverage or independent factual certification.

RGB here means three 8-bit unsigned channel values per pixel, not a statement about all RGB encodings. One byte is 8 bits. Raw payload W*H*C*bits_per_channel/8 assumes tightly packed channel data with no padding. 3*2*3*8/8=18 bytes. File headers/compression/metadata can change file size. Grayscale practice:4*2*1*8/8=8 bytes. Common mistake: confusing pixel positions with stored channel values.

Examples are invented for explanation. Watching media does not record an assessment or mastery. Practice answers belong here for tutor review, not in the final practice scene.
