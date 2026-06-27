#!/usr/bin/python3

import os
import sys

import re
import base64
import random
import sqlite3
import argparse

import dateutil.parser as dateparser

from typing import List, Literal, Dict


class Node(object):
    def __init__(self, i = None, doc = None, meta = None):
        self.id   = i    if i    else []
        self.doc  = doc  if doc  else []
        self.meta = meta if meta else []

    def append(self, i, doc, meta):
        self.id  .append(i)
        self.doc .append(doc)
        self.meta.append(meta)

    def get(self):
        b = 0

        while b < len(self.id):
            # do batching for better performance, but there is a maximum batch
            # size of 5461
            n = min(4096, len(self.id) - b)
            e = b + n

            yield Node(self.id  [b:e],
                       self.doc [b:e],
                       self.meta[b:e])
            b = e


class ChromaDB(object):
    def __init__(self, path, nres):
        import chromadb

        self.path = path
        self.nres = nres

        self.conn = chromadb.PersistentClient(path = self.path)
        self.coll = self.conn.get_or_create_collection('default')

    def insert(self, node):
        for n in node.get():
            for i in n.id:
                print(f'INFO: updating {i}')

            self.coll.upsert(documents = n.doc,
                             metadatas = n.meta,
                             ids       = n.id)
        return self

    def delete(self, node):
        for n in node.get():
            for i in n.id:
                print(f'INFO: deleting {i}')

            self.coll.delete(where = {'key': {'$in': n.id}})

    async def query(self,
                    query:     List[str],
                    nres:      int         = 0,
                    where:     Dict | None = None,
                    where_doc: Dict | None = None):
        return self.coll.query(query_texts    = query,
                               n_results      = nres if nres else self.nres,
                               where          = where,
                               where_document = where_doc)

    async def get(self,
                  ids:       List[str] | None = None,
                  where:     Dict      | None = None,
                  where_doc: Dict      | None = None,
                  limit:     int       | None = None,
                  offset:    int       | None = None):
        return self.coll.get(ids            = ids,
                             where          = where,
                             where_document = where_doc,
                             limit          = limit,
                             offset         = offset)

    def get_items(self):
        return self.coll.get(include = [])['ids']

    # https://github.com/chroma-core/chroma-mcp/blob/main/src/chroma_mcp/server.py
    # https://gofastmcp.com/v2/patterns/decorating-methods
    def serve(self):
        import mcp.server.fastmcp as fastmcp

        mcp = fastmcp.FastMCP('chroma')

        mcp.tool()(self.query)
        mcp.tool()(self.get)

        mcp.run(transport = 'stdio')
        sys.exit(0)


class Markdown(object):
    # https://github.com/miyuchina/mistletoe/issues/262
    rend = None

    # level fix
    pat2 = re.compile('(?:' + '|'.join([
        # acm
        r'\d ',
        r'\d\. ',
        # ieee
        r'I\. ',   r'II\. ',   r'III\. ',   r'IV\. ',  r'V\. ',
        r'VI\. ',  r'VII\. ',  r'VIII\. ',  r'IX\. ',  r'X\. ',
        r'XI\. ',  r'XII\. ',  r'XIII\. ',  r'XIV\. ', r'XV\. ',
        r'XVI\. ', r'XVII\. ', r'XVIII\. ', r'XIX\. ', r'XX\. ',
        # common
        r'Abstract$',
        r'ABSTRACT$',
        r'Introduction$',
        r'INTRODUCTION$',
        r'Background$',
        r'BACKGROUND$',
        r'Related Work$',
        r'RELATED WORK$',
        r'Conclusions?$',
        r'CONCLUSIONS?$',
        r'Acknowledgements?$',
        r'ACKNOWLEDGEMENTS?$',
        r'References?$',
        r'REFERENCES?$'
    ]) + ')')

    pat3 = re.compile('(?:' + '|'.join([
        # acm
        r'\d\.\d ',
        r'\d\.\d\. ',
        # ieee
        r'[A-H]\. '
    ]) + ')')

    patz = re.compile('(?:' + '|'.join([
        # acm
        r'CCS Concepts$',
        r'CCS CONCEPTS$',
        r'Keywords$',
        r'KEYWORDS$',
        r'ACM Reference Format',
        r'ACM Reference format',
    ]) + ')')

    def __init__(self, file):
        import mistletoe
        import mistletoe.markdown_renderer as markdown_renderer

        self.pos  = ['' for _ in range(8)]
        self.tag  =  ''
        self.blks =  []
        self.segs =  []

        with open(file) as fd:
            self.doc = mistletoe.Document(fd)

        # hack
        if not Markdown.rend:
            Markdown.rend = markdown_renderer.MarkdownRenderer()

    def post(self):
        if not self.tag:
            self.blks = []
        if not self.blks:
            return

        # tag:
        #   heading 1 title | heading 2 title | ...
        # blks:
        #   paragraph 1
        #   paragraph 2
        #   ...
        self.segs.append((self.tag, self.blks))
        self.blks = []

    def get_text(self, node):
        # hack
        if type(node).__name__ == 'RawText':
            return node.content

        if children := getattr(node, 'children', None):
            return ''.join(self.get_text(c) for c in children)

        return ''

    def walk(self, node):
        match type(node).__name__:
            case 'Heading':
                # level is not always correct. recalculate
                text = self.get_text(node).strip()

                if not self.blks and not self.segs:
                    pos = 1
                elif Markdown.pat2.match(text):
                    pos = 2
                elif Markdown.pat3.match(text):
                    pos = 3
                elif Markdown.patz.match(text):
                    pos = 0
                else:
                    # downgrade to a normal paragraph
                    self.blks.append(f'{"#" * max(node.level, 4)} {text}')
                    return

                # everytime we reach a new heading, finish the last segment
                self.post()

                # the new heading starts a new segment, which also becomes the
                # "last" segment
                if pos:
                    self.pos[pos - 1] = text
                    self.tag = ' | '.join(self.pos[:pos])
                else:
                    self.tag = ''

            case 'Document':
                if children := getattr(node, 'children', None):
                    for c in children:
                        # recursive
                        self.walk(c)

            case 'BlankLine':
                pass

            case _:
                # remove any style (e.g., bold, italic, link...)
                self.blks.append(Markdown.rend.render(node).strip())

    def get(self):
        self.walk(self.doc)

        # the entire file is read, now finish the last segment
        self.post()

        for c in self.segs:
            yield c


class MarkerDB(object):
    def __init__(self, path):
        self.path = path

    def get_item_marker(self, top, key, val):
        print(f'INFO: parsing {val}')

        mark = Markdown(val)

        curr = [] # current chunk
        toks = 0  # num of tokens in the chunk

        for i, (tag, blks) in enumerate(mark.get()):
            # tag:
            #   heading 1 title | heading 2 title | ...
            # blks:
            #   paragraph 1
            #   paragraph 2
            #   ...

            # paragraphs in total might be longer than the desired chunk size.
            # split further
            j = 0
            m = len(blks) - 1

            for k, b in enumerate(blks):
                # split into words/tokens
                l = len(b.split())

                curr.append(b)
                toks += l

                # ensure each chunk is properly ended
                if toks < top and k < m:
                    continue

                # add a title
                ptag = f'{tag} | Part {j}'
                curr.insert(0, f'title: {ptag}\n\n-----')

                # form the chunk
                text = '\n\n'.join(curr)

                # strategy: replicate the last paragraph from the last chunk as
                # the first paragraph of this (new) chunk. doing this can make
                # these two chunks semantically more similar (so that they can
                # be retrieved together more easily)
                curr = [curr[-1]]
                toks =  l

                # metadata that might be used by chroma
                meta = {
                    'key': key,
                    'tag': ptag
                }

                yield f'{key}:{i}:{j}', text, meta

                j += 1

    def get_items(self):
        res = {}

        for f in os.listdir(self.path):
            fn = os.path.join(self.path, f)

            if os.path.isfile(fn) and f.endswith('.md'):
                # simplified: use the file name as the key
                res[f.replace('.md', '')] = fn

        return res

    def update(self, back, top):
        old = back.get_items()
        new = self.get_items()

        add = Node()
        sub = Node()

        # new items to insert
        for i in new:
            if f'{i}:0:0' not in old:
                for e in self.get_item_marker(top, i, new[i]):
                    add.append(*e)

        # old items to delete
        for i in old:
            if (j := i.split(':')[0]) not in new:
                sub.append(j, '', {})

        back.insert(add)
        back.delete(sub)

    def delete(self, back, key):
        old = back.get_items()

        if f'{key}:0:0' in old:
            sub = Node()
            sub.append(key, '', {})

            back.delete(sub)


def parse_args():
    parser = argparse.ArgumentParser(description = 'zotidy')

    parser.add_argument('--doc-dir',
                         required =  True,
                         help     = 'Document directory')

    parser.add_argument('--doc-max-tokens-per-chunk',
                         type     =  int,
                         default  =  1024,
                         help     = 'Maximum number of tokens in each chunk')

    parser.add_argument('--db-dir',
                         required =  True,
                         help     = 'Chroma database directory')

    parser.add_argument('--db-update',
                         action   = 'store_true',
                         help     = 'Update the Chroma database')

    parser.add_argument('--db-delete',
                         help     = 'Delete one key from the Chroma database')

    parser.add_argument('--db-num-results',
                         type     =  int,
                         default  =  10,
                         help     = 'Default number of results returned from each query')

    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    if args.db_update:
        MarkerDB(args.doc_dir).update(ChromaDB(args.db_dir,
                                               args.db_num_results),
                                      args.doc_max_tokens_per_chunk)

    elif args.db_delete:
        MarkerDB(args.doc_dir).delete(ChromaDB(args.db_dir,
                                               args.db_num_results),
                                      args.db_delete)

    else:
        ChromaDB(args.db_dir, args.db_num_results).serve()
