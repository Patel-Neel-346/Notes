GPT

genrative pre-trained transformer

it generates based on pre feeded data
transforms input into predictable output


step 1 : tokenise and vector embadding 

- firstly it converts input text to tokens - tiktokenizer
- then based on that token it does vector embading 


step 2: positional encoding

- we also have to maintain order of token where it was in order to keep sentense 
  meaningful

eg. dog chasing cat !== cat chasing dog

both sentance have similar tokens but order of token decides the meaning


3. Self attension : allow embadding to talk to each other 

		context of the word is maintained 
		national bank and river bank : meaning of "bank"

types : single head 
	multi head 





next step : de-tokenise the output : making it human readble



two phases : 

	- training phase : feeding available data to modal
	- inferencing phase : using that data generating output


this was the hight level design under standing that how llm work 

not going deep down into levels - abstraction 

should focuse on implementing this capabilities of AI into application in usefull manner as application developer