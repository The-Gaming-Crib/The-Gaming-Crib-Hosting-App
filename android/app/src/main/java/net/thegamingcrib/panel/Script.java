package net.thegamingcrib.panel;

/** Runs inside a panel page: fills and remembers the login form, and only on the login page. */
class Script {
    static final String LOGIN = "(function(c){if(window.__tgc)return;window.__tgc=1;"
            + "function q(s){return document.querySelector(s)}"
            + "function fields(){if(location.pathname.indexOf(c.path)!==0)return null;"
            + "return{u:q('input[name=username],input[name=user]'),p:q('input[type=password]')}}"
            + "function set(e,v){Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(e,v);"
            + "e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))}"
            + "function save(){var f=fields();if(!f)return;"
            + "if(f.p){if(f.p.value)prompt('tgc','save\\n'+(f.u?f.u.value:'')+'\\n'+f.p.value)}"
            + "else if(f.u&&f.u.value)prompt('tgc','user\\n'+f.u.value)}"
            + "document.addEventListener('submit',save,true);"
            + "document.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('button,input[type=submit]'))save()},true);"
            + "document.addEventListener('keydown',function(e){if(e.key==='Enter')save()},true);"
            + "var done;setInterval(function(){var f=fields();if(!f||!c.secret)return;var e=f.p||f.u;"
            + "if(!e||e===done||e.value)return;done=e;"
            + "if(f.u&&c.name)set(f.u,c.name);if(f.p)set(f.p,c.secret);"
            + "var step=f.p?'pass':'user';if(!c[step]||(f.u&&!c.name))return;c[step]=false;"
            + "setTimeout(function(){var b=e.form&&e.form.querySelector('button[type=submit],input[type=submit],button:not([type])');"
            + "if(b){prompt('tgc','sent\\n'+step);b.click()}},400)},500)})";
}
