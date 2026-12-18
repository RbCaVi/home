import sys
import re

from lark import Lark, Transformer, v_args

# hi i made a modified json
# i added trailing commas, word keys, and multiline strings
# i wil call it son
# for Son 😭 Object Notation

son_grammar = r"""
    ?start: value

    ?value: object
          | array
          | string
          | SIGNED_NUMBER      -> number
          | "true"             -> true
          | "false"            -> false
          | "null"             -> null

    array  : "[" [value ("," value)*] ","? "]"
    object : "{" [pair ("," pair)*] ","? "}"
    pair   : (string | ident) ":" value

    ident : CNAME

    // i want a regex that can handle multiline strings
    // with or without embedded newlines
    // allowed escapes: 
    // \\ \' \" \n \t \xHH \<newline> \<space>
    // normal strings have no embedded newlines
    // escaped newlines are ignored
    // a multiline string's first and last lines are ignored
    // leading spaces on a line (until an escaped one) are ignored

    // you can include up to 2 quotes inside a triple quoted string

    // '''
    // hi
    // '''
    // will evaluate to "hi"

    // '''hi
    // '''
    // is invalid

    // "hi \
    //    it's time"
    // evaluates to "hi it's time"

    // so we have the characters
    // inside any string we can have umm [^\n"'\\]|\\\\|\\\'|\\\"|\\n|\\t|\\\n|\\ |\\[xX][0-9a-fA-F]{2}
    // single quote strings can also have \"
    // double quote strings can also have \'
    // triple quote strings can have up to 2 unescaped quote at any point

    // let's Craft!

    string : SINGLE_STRING_1 | SINGLE_STRING_2 | TRIPLE_STRING_1 | TRIPLE_STRING_2

    STR_CHAR_ANY : /[^\n"'\\]|\\\\|\\\'|\\\"|\\n|\\t|\\\n|\\ |\\[xX][0-9a-fA-F]{2}/

    STR_CHAR_SINGLE_1 : STR_CHAR_ANY | /\"/
    STR_CHAR_SINGLE_2 : STR_CHAR_ANY | /\'/

    // for some reason, /|\"|\""/ is not concatenated properly and ands up alternating the previous expression with the rest of the alternatives
    STR_CHAR_TRIPLE_1 : (STR_CHAR_SINGLE_1 | "\n") ( | "\'" | "\'\'")
    STR_CHAR_TRIPLE_2 : (STR_CHAR_SINGLE_2 | "\n") ( | "\"" | "\"\"")

    SINGLE_STRING_1 : "'" STR_CHAR_SINGLE_1* "'"
    SINGLE_STRING_2 : "\"" STR_CHAR_SINGLE_2* "\""
    TRIPLE_STRING_1 : "'''" WS_INLINE? "\n" ( | "\'" | "\'\'") STR_CHAR_TRIPLE_1* "\n" WS_INLINE? "'''"
    TRIPLE_STRING_2 : "\"\"\"" WS_INLINE? "\n" ( | "\"" | "\"\"") STR_CHAR_TRIPLE_2* "\n" WS_INLINE? "\"\"\""

    %import common.SIGNED_NUMBER
    %import common.CNAME
    %import common.WS
    %import common.WS_INLINE

    %ignore WS
"""


class TreeToJson(Transformer):
    @v_args(inline=True)
    def string(self, s):
        print(s.type)
        if s.startswith("'''") or s.startswith('"""'):
            s = s[3:-3]
            lines = s.split('\n')[1:-1]
            lines = [line.lstrip() for line in lines]
            s = '\n'.join(lines)
        else:
            s = s[1:-1]
        def unescape(m):
            s = m[0]
            print(s, m)
            escapes = {
                '\\\\': '\\',
                '\\\'': '\'',
                '\\\"': '\"',
                '\\n': '\n',
                '\\t': '\t',
                '\\ ': ' ',
                '\\\n': '\n',
            }
            if s in escapes:
                return escapes[s]
            if s[1].lower() == 'x':
                return int(s[2:], 16)
        s = re.sub('\\\\\\\\|\\\\\\\'|\\\\\\\"|\\\\n|\\\\t|\\\\\\n|\\\\ |\\\\[xX][0-9a-fA-F]{2}', unescape, s)
        return s

    @v_args(inline=True)
    def ident(self, s):
        return s[:]

    array = list
    pair = tuple
    object = dict
    number = v_args(inline=True)(float)

    null = lambda self, _: None
    true = lambda self, _: True
    false = lambda self, _: False

### Create the SON parser with Lark, using the LALR algorithm
son_parser = Lark(son_grammar, parser='lalr',
                   lexer='basic',
                   propagate_positions=False,
                   maybe_placeholders=False,
                   transformer=TreeToJson())
loads = son_parser.parse

def load(f):
    return loads(f.read())

def test():
    test_son = '''
        {
            empty_object : {},
            "empty_array"  : [],
            "booleans"     : { "YES" : true, "NO" : false },
            "numbers"      : [ 0, 1, -2, 3.3, 4.4e5, 6.6e-7 ],
            "strings"      : [ "This", [ "And" , "Tha\
            t", "And a \\"b" ] ],
            "nothing"      : null,
            'single_multi': """
            hi
            \"""grah\"""
            """
        }
    '''

    j = parse(test_son)
    print(j)

# print the regexes for each terminal
#for t in son_parser.terminals: print(t.name, repr(t.pattern.to_regexp()))

if __name__ == '__main__':
    test()