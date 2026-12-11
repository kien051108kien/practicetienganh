window.MITO_READY=(async()=>{
  const encoded=(window.MITO_PARTS||[]).join("");
  if(encoded.length!==14372)throw new Error("Mitochondria question data is incomplete");
  if(typeof DecompressionStream==="undefined")throw new Error("This browser does not support compressed question data");
  const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
  const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"));
  const questions=JSON.parse(await new Response(stream).text());
  if(!Array.isArray(questions)||questions.length!==60)throw new Error("Expected 60 questions");
  window.MITO_QUESTIONS=questions;
  return questions;
})().catch(error=>{console.error(error);window.MITO_QUESTIONS=null;throw error;});
