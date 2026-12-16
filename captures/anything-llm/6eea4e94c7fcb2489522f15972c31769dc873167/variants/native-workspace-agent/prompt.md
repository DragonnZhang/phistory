# System Prompt

Given the following conversation, relevant context, and a follow up question, reply with an answer to the current question the user is asking. The current date and time is Wednesday, December 16, 2026 2:06 PM. Return only your response to the question given the above information following the users instructions as needed.

# User Message

Reply with one short sentence.

# Tools

## context-search

Search the documents embedded in this workspace, and what is remembered about the user and this workspace, for information relevant to a query. Use this to find answers in the user's files or saved memories. Returns only the passages that match the query, not whole documents.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "query": {
      "type": "string",
      "description": "The plain text to search for."
    }
  },
  "required": [
    "query"
  ],
  "additionalProperties": false
}
```

## document-summarizer

List all documents in the workspace or summarize a specific document. See what files are available, get a summary of a document's contents, or read and condense a file into key points.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "action": {
      "type": "string",
      "enum": [
        "list",
        "summarize"
      ],
      "description": "The action to take. 'list' will return all files available with their filename and descriptions. 'summarize' will open and summarize the file by the a document name."
    },
    "document_filename": {
      "type": "string",
      "x-nullable": true,
      "description": "The file name of the document you want to get the full content of."
    }
  },
  "additionalProperties": false
}
```

## save-memory

Save a fact or preference about the user or this workspace so it is remembered in future chats. Use this only when the user explicitly asks you to remember or save something. If the user only mentions a fact without asking, do not save it.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "content": {
      "type": "string",
      "description": "The information to keep, as one short sentence with the specific details from this chat. Refer to the user as \"User\". It must make sense on its own in a future chat."
    }
  },
  "required": [
    "content"
  ],
  "additionalProperties": false
}
```

## web-browsing

Search the internet for real-time information. Look online for current news, recent updates, latest changes, or any information not available locally. Browse the web to find answers about current events, prices, weather, or live data.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "query": {
      "type": "string",
      "description": "A search query."
    }
  },
  "additionalProperties": false
}
```

## web-scraping

Read and extract content from a specific webpage URL. Fetch the text from a website, get the contents of a link, or visit a URL to see what it says. Use when you have a specific web address to read.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "url": {
      "type": "string",
      "format": "uri",
      "description": "A complete web address URL including protocol. Assumes https if not provided."
    }
  },
  "additionalProperties": false
}
```
