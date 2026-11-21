# Radio Syntea audio analysis

Machine transcript analysis of all 16 downloaded Computer Vision episodes. The local recogniser is useful for aggregate style, pacing and repetition; it is not an official transcript.

## Aggregate

- Episodes: **16**; total audio: **198.3 minutes**.
- Episode length: **10.5–14.8 minutes**, mean **12.4**.
- Words: **1734–2527**, mean **2119**; mean pace **171 words/minute**.
- Average sentence: **10.8 words**; **284** question marks across the series.
- Explicit teaching signals: intro cues in **4/16** episodes, recap cues in **11/16**, and example cues in **15/16**.
- Conversational cue counts: **1307** across the series (agreement, fillers, `so`, `right`, `okay`); many are pedagogically useful, but they also explain the spoken verbosity.
- Exact repeated eight-word sequence tokens: **0.2%** of the corpus.

## Episode table

| # | Episode | Min | Words | WPM | Questions | Avg sentence |
|---:|---|---:|---:|---:|---:|---:|
| 1 | See the World How Your Brain Really Sees It | 12.3 | 2198 | 178 | 24 | 10.7 |
| 2 | From Dark Rooms to Smartphones The Camera Story | 12.7 | 2399 | 189 | 11 | 11.8 |
| 3 | How Light Becomes Numbers Inside Your Camera Sensor | 12.3 | 2037 | 166 | 17 | 10.1 |
| 4 | Filtering Reality How Convolution Shapes Every Image You See | 14.8 | 2527 | 171 | 18 | 11.8 |
| 5 | Seeing Images as Waves The Fourier Transform Explained | 12.0 | 2065 | 172 | 9 | 10.3 |
| 6 | Cleaning Up Pixels The Math Behind Image Filters | 13.2 | 2264 | 172 | 13 | 11.4 |
| 7 | Beyond the Blob How Machines Learn to See Shapes | 12.3 | 2091 | 170 | 16 | 11.4 |
| 8 | Where Do Objects End The Math Behind Edge Detection | 14.3 | 2473 | 173 | 20 | 11.3 |
| 9 | How Computers Learn to See Corners and Key Points | 13.0 | 2213 | 170 | 29 | 10.8 |
| 10 | Billions of Parameters How Deep Learning Sees the World | 13.0 | 2181 | 167 | 24 | 9.8 |
| 11 | How Machines Learn to See and Recognize Images | 11.2 | 1902 | 170 | 17 | 11.2 |
| 12 | Teaching Machines to See Every Pixel With Meaning | 12.3 | 2077 | 169 | 20 | 9.5 |
| 13 | Can Computers Really See The World Around Them | 11.1 | 1811 | 163 | 19 | 9.8 |
| 14 | Unpacking the Hidden Data Behind Every Video Frame | 11.0 | 1844 | 167 | 17 | 10.5 |
| 15 | How Your Phone Tracks Faces and Everything Else | 12.1 | 2094 | 173 | 16 | 10.4 |
| 16 | When Machines Learn to Watch and Understand Human Movement | 10.5 | 1734 | 165 | 14 | 11.5 |

## Repeated phrases

| Phrase | Episodes/positions |
|---|---:|
| the most of the most of the most | 5 |
| most of the most of the most of | 4 |
| of the most of the most of the | 4 |
| the camera lens is very sensitive to camera | 4 |
| camera lens is very sensitive to camera shake | 4 |
| and we will see you in the next | 4 |
| we will see you in the next episode | 4 |
| clara great to have you back great to | 3 |
| great to have you back great to be | 3 |
| that is a good way to put it | 3 |
| we have covered a lot of ground today | 3 |
| clara great to have you back always a | 3 |
| great to have you back always a pleasure | 3 |
| to have you back always a pleasure and | 3 |
| have you back always a pleasure and yeah | 3 |
| you back always a pleasure and yeah that | 3 |
| of x equals h of x times s | 3 |
| x equals h of x times s of | 3 |
| equals h of x times s of x | 3 |
| i think we have covered a lot of | 3 |
| think we have covered a lot of ground | 3 |
| thank you so much for breaking all of | 3 |
| today on radio cintia we are diving into | 3 |

## Pattern found

- Strong teaching shape: a concrete situation or question, definition, an example, a misconception, a recap and a closing prompt.
- Conversational bridges are frequent: agreement tokens, restatement and co-host acknowledgement add warmth but often add no new content.
- Episodes run 10.5–14.8 minutes (mean 12.4) and typically carry several concepts in one listening block. The material remains clear, but the recap-and-close pattern plus conversational cues makes later episodes feel longer than their teaching payload requires.
- The useful improvement is not a different voice style. It is tighter structure: one central question, no more than three teaching beats, one worked example, one misconception and one recap sentence.

## Writing direction adopted in Learning Hub

`radio-feature` keeps the familiar two-host teaching conversation but removes greetings, repeated roadmaps and repeated summaries. Medium targets roughly 3–5 minutes and Long roughly 5–8 minutes, so an on-demand episode can be listened to twice with spacing rather than becoming one long passive sit.
