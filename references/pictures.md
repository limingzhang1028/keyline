# Producing pictures

Every project needs one command that turns the current result into something the user can look at and writes it to the `{out}` folder. Without it, every card needs a picture made by hand, and before long only text is sent.

## What to show

| Project | Show the user | How |
|---|---|---|
| 3D models, CAD | the part in question enlarged, exploded, or as section or elevation | read the triangles from the result file, draw them with three.js and capture with `pdd shot`; sections and elevations with matplotlib |
| Web pages, software interfaces | the real page at the step in question | start the service and capture with `pdd shot` or a browser tool |
| Algorithms, optimisation | input and output of a real example side by side | matplotlib |
| Background services, scripts | a set of real inputs and responses as a small table | no picture needed; state it with `--no-picture` when calling `card` |
| Document and report generation | the finished page | convert to PDF, then to a picture |
| Robots, simulation | the decisive moments, with problems circled in red | the software's own rendering |

Take the data from the final result, not from intermediate variables. An intermediate variable can be right while the result is wrong.

## Rules for pictures

- Emphasise only the part to be reviewed; fade the rest or make it transparent.
- Number the items: 1, 2, 3. The user will say "number 2 is wrong".
- For changes, show before and after from the same angle and at the same scale.
- When offering options, draw every one of them; do not draw one and describe the other in words.
- State units. Mark invented data, schematic parts and inferences in the picture itself.
- Titles, labels and legends use formal technical terms, no slang and no metaphors.
- Open the picture yourself before sending: nothing hidden, cut off or overlapping, and the count matches the text.

## Pictures on the board

The board and the overview strip above each card are drawn by the program. Your only task is to choose a recognisable picture for every block and crop it to the essential part with `part pic`, about twice as wide as high. A block's picture is no larger than a business card; a complete drawing shrunk to that size shows nothing, so crop it. When a result is produced again, its picture is renewed automatically. Look at the board yourself once it is open, and crop again where the content is not recognisable.

## Sending pictures to the user

If there is a tool for sending files, use it so that the picture appears next to the conversation; otherwise give the full path. Then ask one question with the question dialog.

## Screenshots

Capture web pages, software interfaces and pictures drawn with web technology with this command only; do not start a browser yourself:

```
pdd shot page.html picture.png --size 1280x860
```

- The page is a file in the project or the URL of a local service, for example `http://localhost:5173/`, optionally followed by `?` and `#`.
- To register a result, write `--make "pdd shot page.html {out}/page.png"` directly.
- For 3D content, add `--three --wait 15000`. For pages that need time to load, add `--wait` in milliseconds. For a sharper picture, add `--scale 1.5`.
- It also works inside sandboxes: the board service takes the screenshot, and no permission is needed.
- If a page shows content only after input or clicks, let it load a sample through the URL, for example `page.html#sample`, and use the same command. Use a browser tool or Playwright only where interaction is indispensable.
- For text in other scripts, set a matplotlib font that contains the characters, for example `plt.rcParams['font.family'] = 'Microsoft YaHei'` for Chinese.
