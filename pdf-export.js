(function(){
  const esc = value => String(value ?? "").replace(/[&<>"]/g, ch => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[ch]));
  const letters = ["A","B","C","D","E","F"];
  window.exportQuestionPdf = function({title,groups}){
    if(!Array.isArray(groups)||!groups.length){alert("Chưa có dữ liệu câu hỏi để xuất PDF.");return;}
    const win=window.open("","_blank");
    if(!win){alert("Trình duyệt đang chặn cửa sổ xuất PDF. Hãy cho phép mở cửa sổ bật lên rồi thử lại.");return;}
    let globalNo=0;
    const questionSections=groups.map(group=>{
      const qs=group.questions||[];
      const cards=qs.map(q=>{
        globalNo++;
        const opts=(q.opts||[]).map((opt,i)=>'<li><b>'+letters[i]+'.</b> '+esc(opt)+'</li>').join("");
        return '<article class="question"><div class="qmeta"><b>Câu '+globalNo+'</b><span>'+esc(q.topic||"")+(q.level?" · "+esc(q.level):"")+'</span></div><p class="prompt">'+esc(q.q)+'</p><ol class="choices" type="A">'+opts+'</ol>'+(q.src?'<div class="source">'+esc(q.src)+'</div>':"")+'</article>';
      }).join("");
      return '<section><h2>'+esc(group.title)+'</h2>'+cards+'</section>';
    }).join("");
    globalNo=0;
    const answerSections=groups.map(group=>{
      const qs=group.questions||[];
      const cards=qs.map(q=>{
        globalNo++;
        const answerIndex=Number(q.a);
        const correct=(q.opts||[])[answerIndex];
        const specific=Array.isArray(q.optionExp)&&q.optionExp.length?'<div class="option-explanations"><b>Giải thích từng lựa chọn:</b><ul>'+q.optionExp.map((v,i)=>'<li><b>'+letters[i]+'.</b> '+esc(v)+'</li>').join("")+'</ul></div>':"";
        return '<article class="answer"><div class="qmeta"><b>Câu '+globalNo+'</b><span>'+esc(q.topic||"")+'</span></div><p><b>Đáp án đúng: '+letters[answerIndex]+'.</b> '+esc(correct)+'</p>'+(q.exp?'<p><b>Giải thích:</b> '+esc(q.exp)+'</p>':"")+(q.wrongExp?'<p><b>Lưu ý các lựa chọn khác:</b> '+esc(q.wrongExp)+'</p>':"")+specific+(q.src?'<div class="source">'+esc(q.src)+'</div>':"")+'</article>';
      }).join("");
      return '<section><h2>'+esc(group.title)+'</h2>'+cards+'</section>';
    }).join("");
    const html='<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(title)+'</title><style>'+
      '@page{size:A4;margin:15mm 14mm 17mm}*{box-sizing:border-box}body{font:11pt/1.5 Arial,Helvetica,sans-serif;color:#172235;margin:0}h1{font-size:21pt;text-align:center;margin:0 0 6mm;color:#183b67}h2{font-size:15pt;color:#183b67;border-bottom:2px solid #d5e1f0;padding:0 0 2mm;margin:8mm 0 4mm}h3{font-size:13pt}.subtitle{text-align:center;color:#5b6878;margin:0 0 8mm}.part{font-size:18pt;text-align:center;color:#183b67;margin:0 0 6mm}.question,.answer{break-inside:avoid-page;page-break-inside:avoid;border:1px solid #dce4ef;border-radius:7px;padding:3.2mm 4mm;margin:0 0 3mm}.qmeta{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;color:#43536b;font-size:9.5pt}.qmeta b{color:#183b67}.qmeta span{color:#65748a}.prompt{font-weight:700;margin:2mm 0}.choices{padding-left:8mm;margin:1.5mm 0}.choices li{margin:1mm 0}.source{font-size:8.5pt;color:#718096;margin-top:2mm}.answer p{margin:1.5mm 0}.answer p:first-of-type{color:#17633f}.option-explanations{font-size:9.5pt;margin-top:2mm}.option-explanations ul{margin:1mm 0;padding-left:6mm}.option-explanations li{margin:1mm 0}.answers-start{break-before:page;page-break-before:always}.toolbar{text-align:center;background:#eef3f9;padding:10px;margin-bottom:10mm;border-radius:8px}.toolbar button{border:0;background:#183b67;color:#fff;padding:10px 18px;border-radius:7px;font-weight:700;font-size:11pt}@media print{.toolbar{display:none}a{color:inherit;text-decoration:none}}'+
      '</style></head><body><div class="toolbar"><button onclick="window.print()">In / Lưu thành PDF</button> — Trong hộp thoại in, chọn “Lưu thành PDF”</div><h1>'+esc(title)+'</h1><p class="subtitle">Tài liệu ôn tập · Tổng hợp câu hỏi và đáp án từ nội dung đang có trên website</p><h2 class="part">PHẦN I – TOÀN BỘ CÂU HỎI</h2>'+questionSections+'<div class="answers-start"><h2 class="part">PHẦN II – ĐÁP ÁN VÀ GIẢI THÍCH</h2>'+answerSections+'</div></body></html>';
    win.document.open();win.document.write(html);win.document.close();
    let printed=false;
    const tryPrint=()=>{if(printed)return;printed=true;try{win.focus();win.print()}catch(e){console.warn(e)}};
    win.onload=()=>setTimeout(tryPrint,350);
    setTimeout(tryPrint,900);
  };
})();
