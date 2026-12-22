// Corte Silencioso IA — tema, filtros de casos e teste de sinais.
(function(){
  var salvo=null; try{salvo=localStorage.getItem('corte-tema')}catch(e){}
  if(salvo) document.documentElement.dataset.tema=salvo;
  document.querySelectorAll('[data-tema-btn]').forEach(function(b){
    b.addEventListener('click',function(){
      var novo=document.documentElement.dataset.tema==='escuro'?'claro':'escuro';
      document.documentElement.dataset.tema=novo;
      try{localStorage.setItem('corte-tema',novo)}catch(e){}
      b.textContent=novo==='escuro'?'☀️ Claro':'🌙 Escuro';
    });
    if(document.documentElement.dataset.tema==='escuro') b.textContent='☀️ Claro';
  });
  // Filtros da página de casos
  var botoes=document.querySelectorAll('[data-filtro]');
  if(botoes.length){
    botoes.forEach(function(b){b.addEventListener('click',function(){
      botoes.forEach(function(x){x.classList.remove('ativo')}); b.classList.add('ativo');
      var f=b.dataset.filtro, visiveis=0;
      document.querySelectorAll('[data-tipo]').forEach(function(c){
        var mostra=f==='todos'||c.dataset.tipo===f;
        c.style.display=mostra?'':'none'; if(mostra)visiveis++;
      });
      var r=document.getElementById('conta-casos');
      if(r) r.textContent=visiveis+' caso(s) nesta lista.';
    })});
  }
  // Teste de sinais
  var sinais=document.querySelectorAll('input[data-sinal]');
  if(sinais.length){
    var saida=document.getElementById('resultado-sinais'), barra=document.getElementById('barra-sinais');
    function calcular(){
      var marcados=0; sinais.forEach(function(s){if(s.checked)marcados++});
      var pct=Math.round(marcados/sinais.length*100);
      if(barra) barra.style.width=pct+'%';
      var texto;
      if(marcados===0) texto='Marque os sinais que você já viu na sua empresa.';
      else if(marcados<=2) texto=marcados+' sinal(is): atenção baixa. Pode ser só economia normal, mas acompanhe as vagas.';
      else if(marcados<=5) texto=marcados+' sinais: atenção média. A empresa pode estar congelando contratação. Hora de se preparar.';
      else texto=marcados+' sinais: atenção alta. Corte silencioso provável. Ative seu plano: IA, ofício e segunda renda.';
      if(saida) saida.textContent=texto;
    }
    sinais.forEach(function(s){s.addEventListener('change',calcular)}); calcular();
  }
  // Copiar texto (roteiros e pedidos)
  document.querySelectorAll('[data-copiar]').forEach(function(b){
    b.addEventListener('click',function(){
      var alvo=document.getElementById(b.dataset.copiar); if(!alvo)return;
      var txt=alvo.innerText||alvo.value||'';
      function ok(){b.textContent='✅ Copiado';setTimeout(function(){b.textContent='📋 Copiar'},2200)}
      if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(txt).then(ok).catch(function(){})}
    });
  });
})();
