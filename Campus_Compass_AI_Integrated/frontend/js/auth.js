(() => {
 const form=document.getElementById('authForm'); if(!form)return;
 const mode=document.getElementById('authMode'), nameWrap=document.getElementById('nameWrap'), submit=document.getElementById('authSubmit'), switcher=document.getElementById('authSwitch'), message=document.getElementById('authMessage');
 let registering=false;
 function render(){nameWrap.hidden=!registering;submit.textContent=registering?'Create account':'Sign in';mode.textContent=registering?'Create your student account':'Welcome back';switcher.textContent=registering?'Already have an account? Sign in':'New to Campus Compass? Create an account';document.getElementById('authName').required=registering;message.textContent='';}
 switcher.addEventListener('click',()=>{registering=!registering;render();});
 form.addEventListener('submit',async e=>{e.preventDefault();message.className='';message.textContent='Please wait…';submit.disabled=true;
  const email=document.getElementById('authEmail').value.trim(),password=document.getElementById('authPassword').value;
  const body={email,password}; if(registering)body.name=document.getElementById('authName').value.trim();
  try{const result=await campusApi(registering?'/auth/register':'/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});localStorage.setItem('campusAccessToken',result.access_token);localStorage.setItem('campusUser',JSON.stringify(result.user));location.href='index.html';}
  catch(err){message.className='auth-error';message.textContent=err.message;}
  finally{submit.disabled=false;}
 });
 if(localStorage.getItem('campusAccessToken'))location.replace('index.html');render();
})();
