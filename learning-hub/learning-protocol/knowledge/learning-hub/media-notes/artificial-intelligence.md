# What does a classifier predict?

Status: authored supplemental teaching note; not official syllabus coverage or independent factual certification.

Classification predicts discrete categories from inputs. Labels are recorded target categories, not automatically error-free truth. Toy examples apple score0.2, pear0.8 illustrate labeled data, not enough to establish performance. Handwritten rule score<0.5=>apple otherwise pear is explicitly not trained.0.7=>pear;practice0.3=>apple. Held-out test data must not drive training/tuning; otherwise evaluation loses independence. Separate validation data can guide tuning; final test is reserved. Common mistake: treating a category prediction or tiny example as accuracy evidence.

Examples are invented for explanation. Watching media does not record an assessment or mastery. Practice answers belong here for tutor review, not in the final practice scene.
