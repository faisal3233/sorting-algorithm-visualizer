# 📊 Sorting Algorithm Visualizer

A desktop application built with **Python and Tkinter** that shows how
sorting algorithms work, step by step, with animated bars.
Made as a DSA (Data Structures & Algorithms) project.

## ✨ Features

- 4 algorithms: **Bubble, Quick, Insertion, Selection Sort**
- Ascending and descending order
- Live counters: comparisons, swaps, passes, total numbers
- **Step Mode**: go one step at a time with `NEXT STEP`, or switch to `AUTO`
- Pause / Resume
- Adjustable animation speed (20 ms – 1000 ms)
- Enter your own numbers, add one number, remove the last one, or generate random numbers
- Color-coded bars: 🟦 Normal, 🟨 Comparing, 🟥 Swapped, 🟩 Sorted
- Responsive UI: fonts and layout scale with the window size
- Custom rounded buttons and a dark theme

## 🧠 Algorithms and Complexity

| Algorithm | Best       | Average    | Worst | Space    | Stable |
|-----------|------------|------------|-------|----------|--------|
| Bubble    | O(n)       | O(n²)      | O(n²) | O(1)     | Yes    |
| Selection | O(n²)      | O(n²)      | O(n²) | O(1)     | No     |
| Insertion | O(n)       | O(n²)      | O(n²) | O(1)     | Yes    |
| Quick     | O(n log n) | O(n log n) | O(n²) | O(log n) | No     |

## 🚀 Installation and Run

Requirements: **Python 3.8+** (tkinter is included with Python).

```bash
git clone https://github.com/faisal3233/sorting-algorithm-visualizer.git
cd sorting-algorithm-visualizer
python sorting_visualizer.py
```

> Linux users: if tkinter is missing, run `sudo apt install python3-tk`

## 🎮 How to Use

1. Select an algorithm from the left sidebar.
2. Choose ASC or DESC order.
3. Type numbers (comma or space separated, 1–999, max 25) and press **USE MY NUMBERS**, or click **RANDOM NUMBERS**.
4. Press **START** to watch it sort, or **STEP MODE** to go manually.
5. Use the **DELAY** slider to change the speed.

Note: when you press START, the app sorts whatever is currently in the numbers text box.

## 🛠️ How It Works

Each algorithm is written as a Python **generator**. It `yield`s after every
comparison or swap, so the UI can redraw the bars and then continue with
`root.after()` without freezing the window.

## 🔮 Future Improvements

- Merge Sort and Heap Sort
- Sound effects
- Bigger arrays with a size slider
- Export stats as a report

## 📄 License

MIT License. See [LICENSE](LICENSE).

## 👤 Author

**Faisal Hussain** – [GitHub](https://github.com/faisal3233)
