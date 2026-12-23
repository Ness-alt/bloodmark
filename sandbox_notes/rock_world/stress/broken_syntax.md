---
title: Broken Syntax Torture Fixture
type: stress
tags: [rock_world, stress, broken]
---

# Broken Syntax Fixture

Trailing spaces at the end of this line.   
And another line with three trailing spaces.   

## Ragged table

| Column A | Column B | Column C |
| --- | --- |
| one | two | three |
| only one |
| a | b | c | d | e |
| missing | cell |

## Deeply nested list (10 levels)

- level 1
  - level 2
    - level 3
      - level 4
        - level 5
          - level 6
            - level 7
              - level 8
                - level 9
                  - level 10

## Unclosed emphasis and links

This **bold run never ends and the *italic also drifts.

[this link label is never closed](../minerals/cinnabar.md

[deliberately missing target](../minerals/does_not_exist.md)

[deliberately missing directory](../mines/no_such_mine.md)

[broken anchor](#nowhere)

A stray closing bracket ] and a stray closing parenthesis ) float here.

## Ragged task list

- [x] checked task with trailing spaces   
- [ ] unchecked task   
- [y] invalid marker   

## Unclosed inline code

This `inline code run never closes and continues to the next line

## Unclosed blockquote

> a quote that never gets a blank line before the next block
a plain line glued to the quote

## Unclosed fences

```python
def broken(:
    return "this fence never closes"

## Content after the unclosed fence

This heading and paragraph sit inside the never-closed fence.
| ragged | table | inside fence |
| --- |

