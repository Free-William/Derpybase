decisions.csv
decision,ask,stakes,area,verdict,chosen,why
dic-vocab,Should the three planners' word lists become one vocabulary of rows?,reversible,data-first,chosen,one-vocabulary,Hand the extraction to the language thread rather than change three planners whose browser suites need a box
tongue-collisions,"When a word means different things in different places (plans: payer or plan), what do we do?",costly,tongue,chosen,scope-then-ask,People keep their own words; the data settles what can be settled and the rest is asked once

options.csv
decision,id,label,depth,verdict,revisit_if,result
dic-vocab,one-vocabulary,"One shared phrase -> concept table for the hybrids, Flows and Studio planners",sketched,chosen,the plain-English language thread picks its core vocabulary format,"318 phrases, 46 in two or more lists, 3 conflicts (plans: payer vs plan; clinic: practice vs provider)"
dic-vocab,keep-three,Keep three separate word lists,named,data,,Each planner drifts on its own (the 3 conflicts above)
tongue-collisions,scope-then-ask,"Each planner keeps its own words as a scope; where scopes meet, ask 'did you mean?' with a real case, and keep the answer as the person's dialect",built,chosen,,13 colliding phrases found in a shared vocabulary; 0 inside any one planner
tongue-collisions,one-vocabulary,"Merge the three planners into one vocabulary (fork:dic-vocab/one-vocabulary)",tried,saved,the refine proposals show everyone reads a word the same way: then it joins one shared vocabulary,merging turns 3 known collisions into 13 once names for the same meaning are joined
tongue-collisions,first-wins,Pick one meaning per word and use it silently,named,,,changes who or what gets counted with no one told
