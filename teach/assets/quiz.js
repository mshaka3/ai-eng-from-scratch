// Quiz component. Markup:
//   <div class="quiz"><script type="application/json">
//     [{"q": "...", "options": ["...", "..."], "answer": 1, "why": "..."}]
//   </script></div>
// Click an option: immediate right/wrong feedback plus the explanation. Backticks become <code>.
document.querySelectorAll(".quiz").forEach((root) => {
  const questions = Teach.data(root);
  let answered = 0, right = 0;
  const score = document.createElement("p");
  score.className = "quiz-score";
  const update = () => { score.textContent = answered ? `${right} / ${answered} right so far, ${questions.length - answered} to go` : ""; };
  questions.forEach((item, qi) => {
    const box = document.createElement("div");
    box.className = "quiz-q";
    box.innerHTML = `<div class="prompt"><strong>${qi + 1}.</strong> ${Teach.md(item.q)}</div><div class="opts"></div><div class="why" hidden></div>`;
    const opts = box.querySelector(".opts"), why = box.querySelector(".why");
    item.options.forEach((text, oi) => {
      const b = document.createElement("button");
      b.className = "btn opt";
      b.innerHTML = Teach.md(text);
      b.addEventListener("click", () => {
        opts.querySelectorAll("button").forEach((x) => (x.disabled = true));
        const ok = oi === item.answer;
        b.classList.add(ok ? "correct" : "wrong");
        opts.children[item.answer].classList.add("correct");
        why.innerHTML = (ok ? "<strong>Right.</strong> " : "<strong>Not quite.</strong> ") + Teach.md(item.why);
        why.hidden = false;
        answered += 1; right += ok ? 1 : 0; update();
      });
      opts.appendChild(b);
    });
    root.appendChild(box);
  });
  root.appendChild(score);
});
