/**
 * @license React
 * react.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
(function(){'use strict';(function(c,x){"object"===typeof exports&&"undefined"!==typeof module?x(exports):"function"===typeof define&&define.amd?define(["exports"],x):(c=c||self,x(c.React={}))})(this,function(c){function x(a){if(null===a||"object"!==typeof a)return null;a=V&&a[V]||a["@@iterator"];return"function"===typeof a?a:null}function w(a,b,e){this.props=a;this.context=b;this.refs=W;this.updater=e||X}function Y(){}function K(a,b,e){this.props=a;this.context=b;this.refs=W;this.updater=e||X}function Z(a,b,
e){var m,d={},c=null,h=null;if(null!=b)for(m in void 0!==b.ref&&(h=b.ref),void 0!==b.key&&(c=""+b.key),b)aa.call(b,m)&&!ba.hasOwnProperty(m)&&(d[m]=b[m]);var l=arguments.length-2;if(1===l)d.children=e;else if(1<l){for(var f=Array(l),k=0;k<l;k++)f[k]=arguments[k+2];d.children=f}if(a&&a.defaultProps)for(m in l=a.defaultProps,l)void 0===d[m]&&(d[m]=l[m]);return{$$typeof:y,type:a,key:c,ref:h,props:d,_owner:L.current}}function oa(a,b){return{$$typeof:y,type:a.type,key:b,ref:a.ref,props:a.props,_owner:a._owner}}
function M(a){return"object"===typeof a&&null!==a&&a.$$typeof===y}function pa(a){var b={"=":"=0",":":"=2"};return"$"+a.replace(/[=:]/g,function(a){return b[a]})}function N(a,b){return"object"===typeof a&&null!==a&&null!=a.key?pa(""+a.key):b.toString(36)}function B(a,b,e,m,d){var c=typeof a;if("undefined"===c||"boolean"===c)a=null;var h=!1;if(null===a)h=!0;else switch(c){case "string":case "number":h=!0;break;case "object":switch(a.$$typeof){case y:case qa:h=!0}}if(h)return h=a,d=d(h),a=""===m?"."+
N(h,0):m,ca(d)?(e="",null!=a&&(e=a.replace(da,"$&/")+"/"),B(d,b,e,"",function(a){return a})):null!=d&&(M(d)&&(d=oa(d,e+(!d.key||h&&h.key===d.key?"":(""+d.key).replace(da,"$&/")+"/")+a)),b.push(d)),1;h=0;m=""===m?".":m+":";if(ca(a))for(var l=0;l<a.length;l++){c=a[l];var f=m+N(c,l);h+=B(c,b,e,f,d)}else if(f=x(a),"function"===typeof f)for(a=f.call(a),l=0;!(c=a.next()).done;)c=c.value,f=m+N(c,l++),h+=B(c,b,e,f,d);else if("object"===c)throw b=String(a),Error("Objects are not valid as a React child (found: "+
("[object Object]"===b?"object with keys {"+Object.keys(a).join(", ")+"}":b)+"). If you meant to render a collection of children, use an array instead.");return h}function C(a,b,e){if(null==a)return a;var c=[],d=0;B(a,c,"","",function(a){return b.call(e,a,d++)});return c}function ra(a){if(-1===a._status){var b=a._result;b=b();b.then(function(b){if(0===a._status||-1===a._status)a._status=1,a._result=b},function(b){if(0===a._status||-1===a._status)a._status=2,a._result=b});-1===a._status&&(a._status=
0,a._result=b)}if(1===a._status)return a._result.default;throw a._result;}function O(a,b){var e=a.length;a.push(b);a:for(;0<e;){var c=e-1>>>1,d=a[c];if(0<D(d,b))a[c]=b,a[e]=d,e=c;else break a}}function p(a){return 0===a.length?null:a[0]}function E(a){if(0===a.length)return null;var b=a[0],e=a.pop();if(e!==b){a[0]=e;a:for(var c=0,d=a.length,k=d>>>1;c<k;){var h=2*(c+1)-1,l=a[h],f=h+1,g=a[f];if(0>D(l,e))f<d&&0>D(g,l)?(a[c]=g,a[f]=e,c=f):(a[c]=l,a[h]=e,c=h);else if(f<d&&0>D(g,e))a[c]=g,a[f]=e,c=f;else break a}}return b}
function D(a,b){var c=a.sortIndex-b.sortIndex;return 0!==c?c:a.id-b.id}function P(a){for(var b=p(r);null!==b;){if(null===b.callback)E(r);else if(b.startTime<=a)E(r),b.sortIndex=b.expirationTime,O(q,b);else break;b=p(r)}}function Q(a){z=!1;P(a);if(!u)if(null!==p(q))u=!0,R(S);else{var b=p(r);null!==b&&T(Q,b.startTime-a)}}function S(a,b){u=!1;z&&(z=!1,ea(A),A=-1);F=!0;var c=k;try{P(b);for(n=p(q);null!==n&&(!(n.expirationTime>b)||a&&!fa());){var m=n.callback;if("function"===typeof m){n.callback=null;
k=n.priorityLevel;var d=m(n.expirationTime<=b);b=v();"function"===typeof d?n.callback=d:n===p(q)&&E(q);P(b)}else E(q);n=p(q)}if(null!==n)var g=!0;else{var h=p(r);null!==h&&T(Q,h.startTime-b);g=!1}return g}finally{n=null,k=c,F=!1}}function fa(){return v()-ha<ia?!1:!0}function R(a){G=a;H||(H=!0,I())}function T(a,b){A=ja(function(){a(v())},b)}function ka(a){throw Error("act(...) is not supported in production builds of React.");}var y=Symbol.for("react.element"),qa=Symbol.for("react.portal"),sa=Symbol.for("react.fragment"),
ta=Symbol.for("react.strict_mode"),ua=Symbol.for("react.profiler"),va=Symbol.for("react.provider"),wa=Symbol.for("react.context"),xa=Symbol.for("react.forward_ref"),ya=Symbol.for("react.suspense"),za=Symbol.for("react.memo"),Aa=Symbol.for("react.lazy"),V=Symbol.iterator,X={isMounted:function(a){return!1},enqueueForceUpdate:function(a,b,c){},enqueueReplaceState:function(a,b,c,m){},enqueueSetState:function(a,b,c,m){}},la=Object.assign,W={};w.prototype.isReactComponent={};w.prototype.setState=function(a,
b){if("object"!==typeof a&&"function"!==typeof a&&null!=a)throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");this.updater.enqueueSetState(this,a,b,"setState")};w.prototype.forceUpdate=function(a){this.updater.enqueueForceUpdate(this,a,"forceUpdate")};Y.prototype=w.prototype;var t=K.prototype=new Y;t.constructor=K;la(t,w.prototype);t.isPureReactComponent=!0;var ca=Array.isArray,aa=Object.prototype.hasOwnProperty,L={current:null},
ba={key:!0,ref:!0,__self:!0,__source:!0},da=/\/+/g,g={current:null},J={transition:null};if("object"===typeof performance&&"function"===typeof performance.now){var Ba=performance;var v=function(){return Ba.now()}}else{var ma=Date,Ca=ma.now();v=function(){return ma.now()-Ca}}var q=[],r=[],Da=1,n=null,k=3,F=!1,u=!1,z=!1,ja="function"===typeof setTimeout?setTimeout:null,ea="function"===typeof clearTimeout?clearTimeout:null,na="undefined"!==typeof setImmediate?setImmediate:null;"undefined"!==typeof navigator&&
void 0!==navigator.scheduling&&void 0!==navigator.scheduling.isInputPending&&navigator.scheduling.isInputPending.bind(navigator.scheduling);var H=!1,G=null,A=-1,ia=5,ha=-1,U=function(){if(null!==G){var a=v();ha=a;var b=!0;try{b=G(!0,a)}finally{b?I():(H=!1,G=null)}}else H=!1};if("function"===typeof na)var I=function(){na(U)};else if("undefined"!==typeof MessageChannel){t=new MessageChannel;var Ea=t.port2;t.port1.onmessage=U;I=function(){Ea.postMessage(null)}}else I=function(){ja(U,0)};t={ReactCurrentDispatcher:g,
ReactCurrentOwner:L,ReactCurrentBatchConfig:J,Scheduler:{__proto__:null,unstable_ImmediatePriority:1,unstable_UserBlockingPriority:2,unstable_NormalPriority:3,unstable_IdlePriority:5,unstable_LowPriority:4,unstable_runWithPriority:function(a,b){switch(a){case 1:case 2:case 3:case 4:case 5:break;default:a=3}var c=k;k=a;try{return b()}finally{k=c}},unstable_next:function(a){switch(k){case 1:case 2:case 3:var b=3;break;default:b=k}var c=k;k=b;try{return a()}finally{k=c}},unstable_scheduleCallback:function(a,
b,c){var e=v();"object"===typeof c&&null!==c?(c=c.delay,c="number"===typeof c&&0<c?e+c:e):c=e;switch(a){case 1:var d=-1;break;case 2:d=250;break;case 5:d=1073741823;break;case 4:d=1E4;break;default:d=5E3}d=c+d;a={id:Da++,callback:b,priorityLevel:a,startTime:c,expirationTime:d,sortIndex:-1};c>e?(a.sortIndex=c,O(r,a),null===p(q)&&a===p(r)&&(z?(ea(A),A=-1):z=!0,T(Q,c-e))):(a.sortIndex=d,O(q,a),u||F||(u=!0,R(S)));return a},unstable_cancelCallback:function(a){a.callback=null},unstable_wrapCallback:function(a){var b=
k;return function(){var c=k;k=b;try{return a.apply(this,arguments)}finally{k=c}}},unstable_getCurrentPriorityLevel:function(){return k},unstable_shouldYield:fa,unstable_requestPaint:function(){},unstable_continueExecution:function(){u||F||(u=!0,R(S))},unstable_pauseExecution:function(){},unstable_getFirstCallbackNode:function(){return p(q)},get unstable_now(){return v},unstable_forceFrameRate:function(a){0>a||125<a?console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported"):
ia=0<a?Math.floor(1E3/a):5},unstable_Profiling:null}};c.Children={map:C,forEach:function(a,b,c){C(a,function(){b.apply(this,arguments)},c)},count:function(a){var b=0;C(a,function(){b++});return b},toArray:function(a){return C(a,function(a){return a})||[]},only:function(a){if(!M(a))throw Error("React.Children.only expected to receive a single React element child.");return a}};c.Component=w;c.Fragment=sa;c.Profiler=ua;c.PureComponent=K;c.StrictMode=ta;c.Suspense=ya;c.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED=
t;c.act=ka;c.cloneElement=function(a,b,c){if(null===a||void 0===a)throw Error("React.cloneElement(...): The argument must be a React element, but you passed "+a+".");var e=la({},a.props),d=a.key,k=a.ref,h=a._owner;if(null!=b){void 0!==b.ref&&(k=b.ref,h=L.current);void 0!==b.key&&(d=""+b.key);if(a.type&&a.type.defaultProps)var l=a.type.defaultProps;for(f in b)aa.call(b,f)&&!ba.hasOwnProperty(f)&&(e[f]=void 0===b[f]&&void 0!==l?l[f]:b[f])}var f=arguments.length-2;if(1===f)e.children=c;else if(1<f){l=
Array(f);for(var g=0;g<f;g++)l[g]=arguments[g+2];e.children=l}return{$$typeof:y,type:a.type,key:d,ref:k,props:e,_owner:h}};c.createContext=function(a){a={$$typeof:wa,_currentValue:a,_currentValue2:a,_threadCount:0,Provider:null,Consumer:null,_defaultValue:null,_globalName:null};a.Provider={$$typeof:va,_context:a};return a.Consumer=a};c.createElement=Z;c.createFactory=function(a){var b=Z.bind(null,a);b.type=a;return b};c.createRef=function(){return{current:null}};c.forwardRef=function(a){return{$$typeof:xa,
render:a}};c.isValidElement=M;c.lazy=function(a){return{$$typeof:Aa,_payload:{_status:-1,_result:a},_init:ra}};c.memo=function(a,b){return{$$typeof:za,type:a,compare:void 0===b?null:b}};c.startTransition=function(a,b){b=J.transition;J.transition={};try{a()}finally{J.transition=b}};c.unstable_act=ka;c.useCallback=function(a,b){return g.current.useCallback(a,b)};c.useContext=function(a){return g.current.useContext(a)};c.useDebugValue=function(a,b){};c.useDeferredValue=function(a){return g.current.useDeferredValue(a)};
c.useEffect=function(a,b){return g.current.useEffect(a,b)};c.useId=function(){return g.current.useId()};c.useImperativeHandle=function(a,b,c){return g.current.useImperativeHandle(a,b,c)};c.useInsertionEffect=function(a,b){return g.current.useInsertionEffect(a,b)};c.useLayoutEffect=function(a,b){return g.current.useLayoutEffect(a,b)};c.useMemo=function(a,b){return g.current.useMemo(a,b)};c.useReducer=function(a,b,c){return g.current.useReducer(a,b,c)};c.useRef=function(a){return g.current.useRef(a)};
c.useState=function(a){return g.current.useState(a)};c.useSyncExternalStore=function(a,b,c){return g.current.useSyncExternalStore(a,b,c)};c.useTransition=function(){return g.current.useTransition()};c.version="18.3.1"});
})();

;/**
 * @license React
 * react-dom.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
(function(){/*
 Modernizr 3.0.0pre (Custom Build) | MIT
*/
'use strict';(function(Q,zb){"object"===typeof exports&&"undefined"!==typeof module?zb(exports,require("react")):"function"===typeof define&&define.amd?define(["exports","react"],zb):(Q=Q||self,zb(Q.ReactDOM={},Q.React))})(this,function(Q,zb){function m(a){for(var b="https://reactjs.org/docs/error-decoder.html?invariant="+a,c=1;c<arguments.length;c++)b+="&args[]="+encodeURIComponent(arguments[c]);return"Minified React error #"+a+"; visit "+b+" for the full message or use the non-minified dev environment for full errors and additional helpful warnings."}
function mb(a,b){Ab(a,b);Ab(a+"Capture",b)}function Ab(a,b){$b[a]=b;for(a=0;a<b.length;a++)cg.add(b[a])}function bj(a){if(Zd.call(dg,a))return!0;if(Zd.call(eg,a))return!1;if(cj.test(a))return dg[a]=!0;eg[a]=!0;return!1}function dj(a,b,c,d){if(null!==c&&0===c.type)return!1;switch(typeof b){case "function":case "symbol":return!0;case "boolean":if(d)return!1;if(null!==c)return!c.acceptsBooleans;a=a.toLowerCase().slice(0,5);return"data-"!==a&&"aria-"!==a;default:return!1}}function ej(a,b,c,d){if(null===
b||"undefined"===typeof b||dj(a,b,c,d))return!0;if(d)return!1;if(null!==c)switch(c.type){case 3:return!b;case 4:return!1===b;case 5:return isNaN(b);case 6:return isNaN(b)||1>b}return!1}function Y(a,b,c,d,e,f,g){this.acceptsBooleans=2===b||3===b||4===b;this.attributeName=d;this.attributeNamespace=e;this.mustUseProperty=c;this.propertyName=a;this.type=b;this.sanitizeURL=f;this.removeEmptyString=g}function $d(a,b,c,d){var e=R.hasOwnProperty(b)?R[b]:null;if(null!==e?0!==e.type:d||!(2<b.length)||"o"!==
b[0]&&"O"!==b[0]||"n"!==b[1]&&"N"!==b[1])ej(b,c,e,d)&&(c=null),d||null===e?bj(b)&&(null===c?a.removeAttribute(b):a.setAttribute(b,""+c)):e.mustUseProperty?a[e.propertyName]=null===c?3===e.type?!1:"":c:(b=e.attributeName,d=e.attributeNamespace,null===c?a.removeAttribute(b):(e=e.type,c=3===e||4===e&&!0===c?"":""+c,d?a.setAttributeNS(d,b,c):a.setAttribute(b,c)))}function ac(a){if(null===a||"object"!==typeof a)return null;a=fg&&a[fg]||a["@@iterator"];return"function"===typeof a?a:null}function bc(a,b,
c){if(void 0===ae)try{throw Error();}catch(d){ae=(b=d.stack.trim().match(/\n( *(at )?)/))&&b[1]||""}return"\n"+ae+a}function be(a,b){if(!a||ce)return"";ce=!0;var c=Error.prepareStackTrace;Error.prepareStackTrace=void 0;try{if(b)if(b=function(){throw Error();},Object.defineProperty(b.prototype,"props",{set:function(){throw Error();}}),"object"===typeof Reflect&&Reflect.construct){try{Reflect.construct(b,[])}catch(n){var d=n}Reflect.construct(a,[],b)}else{try{b.call()}catch(n){d=n}a.call(b.prototype)}else{try{throw Error();
}catch(n){d=n}a()}}catch(n){if(n&&d&&"string"===typeof n.stack){for(var e=n.stack.split("\n"),f=d.stack.split("\n"),g=e.length-1,h=f.length-1;1<=g&&0<=h&&e[g]!==f[h];)h--;for(;1<=g&&0<=h;g--,h--)if(e[g]!==f[h]){if(1!==g||1!==h){do if(g--,h--,0>h||e[g]!==f[h]){var k="\n"+e[g].replace(" at new "," at ");a.displayName&&k.includes("<anonymous>")&&(k=k.replace("<anonymous>",a.displayName));return k}while(1<=g&&0<=h)}break}}}finally{ce=!1,Error.prepareStackTrace=c}return(a=a?a.displayName||a.name:"")?bc(a):
""}function fj(a){switch(a.tag){case 5:return bc(a.type);case 16:return bc("Lazy");case 13:return bc("Suspense");case 19:return bc("SuspenseList");case 0:case 2:case 15:return a=be(a.type,!1),a;case 11:return a=be(a.type.render,!1),a;case 1:return a=be(a.type,!0),a;default:return""}}function de(a){if(null==a)return null;if("function"===typeof a)return a.displayName||a.name||null;if("string"===typeof a)return a;switch(a){case Bb:return"Fragment";case Cb:return"Portal";case ee:return"Profiler";case fe:return"StrictMode";
case ge:return"Suspense";case he:return"SuspenseList"}if("object"===typeof a)switch(a.$$typeof){case gg:return(a.displayName||"Context")+".Consumer";case hg:return(a._context.displayName||"Context")+".Provider";case ie:var b=a.render;a=a.displayName;a||(a=b.displayName||b.name||"",a=""!==a?"ForwardRef("+a+")":"ForwardRef");return a;case je:return b=a.displayName||null,null!==b?b:de(a.type)||"Memo";case Ta:b=a._payload;a=a._init;try{return de(a(b))}catch(c){}}return null}function gj(a){var b=a.type;
switch(a.tag){case 24:return"Cache";case 9:return(b.displayName||"Context")+".Consumer";case 10:return(b._context.displayName||"Context")+".Provider";case 18:return"DehydratedFragment";case 11:return a=b.render,a=a.displayName||a.name||"",b.displayName||(""!==a?"ForwardRef("+a+")":"ForwardRef");case 7:return"Fragment";case 5:return b;case 4:return"Portal";case 3:return"Root";case 6:return"Text";case 16:return de(b);case 8:return b===fe?"StrictMode":"Mode";case 22:return"Offscreen";case 12:return"Profiler";
case 21:return"Scope";case 13:return"Suspense";case 19:return"SuspenseList";case 25:return"TracingMarker";case 1:case 0:case 17:case 2:case 14:case 15:if("function"===typeof b)return b.displayName||b.name||null;if("string"===typeof b)return b}return null}function Ua(a){switch(typeof a){case "boolean":case "number":case "string":case "undefined":return a;case "object":return a;default:return""}}function ig(a){var b=a.type;return(a=a.nodeName)&&"input"===a.toLowerCase()&&("checkbox"===b||"radio"===
b)}function hj(a){var b=ig(a)?"checked":"value",c=Object.getOwnPropertyDescriptor(a.constructor.prototype,b),d=""+a[b];if(!a.hasOwnProperty(b)&&"undefined"!==typeof c&&"function"===typeof c.get&&"function"===typeof c.set){var e=c.get,f=c.set;Object.defineProperty(a,b,{configurable:!0,get:function(){return e.call(this)},set:function(a){d=""+a;f.call(this,a)}});Object.defineProperty(a,b,{enumerable:c.enumerable});return{getValue:function(){return d},setValue:function(a){d=""+a},stopTracking:function(){a._valueTracker=
null;delete a[b]}}}}function Pc(a){a._valueTracker||(a._valueTracker=hj(a))}function jg(a){if(!a)return!1;var b=a._valueTracker;if(!b)return!0;var c=b.getValue();var d="";a&&(d=ig(a)?a.checked?"true":"false":a.value);a=d;return a!==c?(b.setValue(a),!0):!1}function Qc(a){a=a||("undefined"!==typeof document?document:void 0);if("undefined"===typeof a)return null;try{return a.activeElement||a.body}catch(b){return a.body}}function ke(a,b){var c=b.checked;return E({},b,{defaultChecked:void 0,defaultValue:void 0,
value:void 0,checked:null!=c?c:a._wrapperState.initialChecked})}function kg(a,b){var c=null==b.defaultValue?"":b.defaultValue,d=null!=b.checked?b.checked:b.defaultChecked;c=Ua(null!=b.value?b.value:c);a._wrapperState={initialChecked:d,initialValue:c,controlled:"checkbox"===b.type||"radio"===b.type?null!=b.checked:null!=b.value}}function lg(a,b){b=b.checked;null!=b&&$d(a,"checked",b,!1)}function le(a,b){lg(a,b);var c=Ua(b.value),d=b.type;if(null!=c)if("number"===d){if(0===c&&""===a.value||a.value!=
c)a.value=""+c}else a.value!==""+c&&(a.value=""+c);else if("submit"===d||"reset"===d){a.removeAttribute("value");return}b.hasOwnProperty("value")?me(a,b.type,c):b.hasOwnProperty("defaultValue")&&me(a,b.type,Ua(b.defaultValue));null==b.checked&&null!=b.defaultChecked&&(a.defaultChecked=!!b.defaultChecked)}function mg(a,b,c){if(b.hasOwnProperty("value")||b.hasOwnProperty("defaultValue")){var d=b.type;if(!("submit"!==d&&"reset"!==d||void 0!==b.value&&null!==b.value))return;b=""+a._wrapperState.initialValue;
c||b===a.value||(a.value=b);a.defaultValue=b}c=a.name;""!==c&&(a.name="");a.defaultChecked=!!a._wrapperState.initialChecked;""!==c&&(a.name=c)}function me(a,b,c){if("number"!==b||Qc(a.ownerDocument)!==a)null==c?a.defaultValue=""+a._wrapperState.initialValue:a.defaultValue!==""+c&&(a.defaultValue=""+c)}function Db(a,b,c,d){a=a.options;if(b){b={};for(var e=0;e<c.length;e++)b["$"+c[e]]=!0;for(c=0;c<a.length;c++)e=b.hasOwnProperty("$"+a[c].value),a[c].selected!==e&&(a[c].selected=e),e&&d&&(a[c].defaultSelected=
!0)}else{c=""+Ua(c);b=null;for(e=0;e<a.length;e++){if(a[e].value===c){a[e].selected=!0;d&&(a[e].defaultSelected=!0);return}null!==b||a[e].disabled||(b=a[e])}null!==b&&(b.selected=!0)}}function ne(a,b){if(null!=b.dangerouslySetInnerHTML)throw Error(m(91));return E({},b,{value:void 0,defaultValue:void 0,children:""+a._wrapperState.initialValue})}function ng(a,b){var c=b.value;if(null==c){c=b.children;b=b.defaultValue;if(null!=c){if(null!=b)throw Error(m(92));if(cc(c)){if(1<c.length)throw Error(m(93));
c=c[0]}b=c}null==b&&(b="");c=b}a._wrapperState={initialValue:Ua(c)}}function og(a,b){var c=Ua(b.value),d=Ua(b.defaultValue);null!=c&&(c=""+c,c!==a.value&&(a.value=c),null==b.defaultValue&&a.defaultValue!==c&&(a.defaultValue=c));null!=d&&(a.defaultValue=""+d)}function pg(a,b){b=a.textContent;b===a._wrapperState.initialValue&&""!==b&&null!==b&&(a.value=b)}function qg(a){switch(a){case "svg":return"http://www.w3.org/2000/svg";case "math":return"http://www.w3.org/1998/Math/MathML";default:return"http://www.w3.org/1999/xhtml"}}
function oe(a,b){return null==a||"http://www.w3.org/1999/xhtml"===a?qg(b):"http://www.w3.org/2000/svg"===a&&"foreignObject"===b?"http://www.w3.org/1999/xhtml":a}function rg(a,b,c){return null==b||"boolean"===typeof b||""===b?"":c||"number"!==typeof b||0===b||dc.hasOwnProperty(a)&&dc[a]?(""+b).trim():b+"px"}function sg(a,b){a=a.style;for(var c in b)if(b.hasOwnProperty(c)){var d=0===c.indexOf("--"),e=rg(c,b[c],d);"float"===c&&(c="cssFloat");d?a.setProperty(c,e):a[c]=e}}function pe(a,b){if(b){if(ij[a]&&
(null!=b.children||null!=b.dangerouslySetInnerHTML))throw Error(m(137,a));if(null!=b.dangerouslySetInnerHTML){if(null!=b.children)throw Error(m(60));if("object"!==typeof b.dangerouslySetInnerHTML||!("__html"in b.dangerouslySetInnerHTML))throw Error(m(61));}if(null!=b.style&&"object"!==typeof b.style)throw Error(m(62));}}function qe(a,b){if(-1===a.indexOf("-"))return"string"===typeof b.is;switch(a){case "annotation-xml":case "color-profile":case "font-face":case "font-face-src":case "font-face-uri":case "font-face-format":case "font-face-name":case "missing-glyph":return!1;
default:return!0}}function re(a){a=a.target||a.srcElement||window;a.correspondingUseElement&&(a=a.correspondingUseElement);return 3===a.nodeType?a.parentNode:a}function tg(a){if(a=ec(a)){if("function"!==typeof se)throw Error(m(280));var b=a.stateNode;b&&(b=Rc(b),se(a.stateNode,a.type,b))}}function ug(a){Eb?Fb?Fb.push(a):Fb=[a]:Eb=a}function vg(){if(Eb){var a=Eb,b=Fb;Fb=Eb=null;tg(a);if(b)for(a=0;a<b.length;a++)tg(b[a])}}function wg(a,b,c){if(te)return a(b,c);te=!0;try{return xg(a,b,c)}finally{if(te=
!1,null!==Eb||null!==Fb)yg(),vg()}}function fc(a,b){var c=a.stateNode;if(null===c)return null;var d=Rc(c);if(null===d)return null;c=d[b];a:switch(b){case "onClick":case "onClickCapture":case "onDoubleClick":case "onDoubleClickCapture":case "onMouseDown":case "onMouseDownCapture":case "onMouseMove":case "onMouseMoveCapture":case "onMouseUp":case "onMouseUpCapture":case "onMouseEnter":(d=!d.disabled)||(a=a.type,d=!("button"===a||"input"===a||"select"===a||"textarea"===a));a=!d;break a;default:a=!1}if(a)return null;
if(c&&"function"!==typeof c)throw Error(m(231,b,typeof c));return c}function jj(a,b,c,d,e,f,g,h,k){gc=!1;Sc=null;kj.apply(lj,arguments)}function mj(a,b,c,d,e,f,g,h,k){jj.apply(this,arguments);if(gc){if(gc){var n=Sc;gc=!1;Sc=null}else throw Error(m(198));Tc||(Tc=!0,ue=n)}}function nb(a){var b=a,c=a;if(a.alternate)for(;b.return;)b=b.return;else{a=b;do b=a,0!==(b.flags&4098)&&(c=b.return),a=b.return;while(a)}return 3===b.tag?c:null}function zg(a){if(13===a.tag){var b=a.memoizedState;null===b&&(a=a.alternate,
null!==a&&(b=a.memoizedState));if(null!==b)return b.dehydrated}return null}function Ag(a){if(nb(a)!==a)throw Error(m(188));}function nj(a){var b=a.alternate;if(!b){b=nb(a);if(null===b)throw Error(m(188));return b!==a?null:a}for(var c=a,d=b;;){var e=c.return;if(null===e)break;var f=e.alternate;if(null===f){d=e.return;if(null!==d){c=d;continue}break}if(e.child===f.child){for(f=e.child;f;){if(f===c)return Ag(e),a;if(f===d)return Ag(e),b;f=f.sibling}throw Error(m(188));}if(c.return!==d.return)c=e,d=f;
else{for(var g=!1,h=e.child;h;){if(h===c){g=!0;c=e;d=f;break}if(h===d){g=!0;d=e;c=f;break}h=h.sibling}if(!g){for(h=f.child;h;){if(h===c){g=!0;c=f;d=e;break}if(h===d){g=!0;d=f;c=e;break}h=h.sibling}if(!g)throw Error(m(189));}}if(c.alternate!==d)throw Error(m(190));}if(3!==c.tag)throw Error(m(188));return c.stateNode.current===c?a:b}function Bg(a){a=nj(a);return null!==a?Cg(a):null}function Cg(a){if(5===a.tag||6===a.tag)return a;for(a=a.child;null!==a;){var b=Cg(a);if(null!==b)return b;a=a.sibling}return null}
function oj(a,b){if(Ca&&"function"===typeof Ca.onCommitFiberRoot)try{Ca.onCommitFiberRoot(Uc,a,void 0,128===(a.current.flags&128))}catch(c){}}function pj(a){a>>>=0;return 0===a?32:31-(qj(a)/rj|0)|0}function hc(a){switch(a&-a){case 1:return 1;case 2:return 2;case 4:return 4;case 8:return 8;case 16:return 16;case 32:return 32;case 64:case 128:case 256:case 512:case 1024:case 2048:case 4096:case 8192:case 16384:case 32768:case 65536:case 131072:case 262144:case 524288:case 1048576:case 2097152:return a&
4194240;case 4194304:case 8388608:case 16777216:case 33554432:case 67108864:return a&130023424;case 134217728:return 134217728;case 268435456:return 268435456;case 536870912:return 536870912;case 1073741824:return 1073741824;default:return a}}function Vc(a,b){var c=a.pendingLanes;if(0===c)return 0;var d=0,e=a.suspendedLanes,f=a.pingedLanes,g=c&268435455;if(0!==g){var h=g&~e;0!==h?d=hc(h):(f&=g,0!==f&&(d=hc(f)))}else g=c&~e,0!==g?d=hc(g):0!==f&&(d=hc(f));if(0===d)return 0;if(0!==b&&b!==d&&0===(b&e)&&
(e=d&-d,f=b&-b,e>=f||16===e&&0!==(f&4194240)))return b;0!==(d&4)&&(d|=c&16);b=a.entangledLanes;if(0!==b)for(a=a.entanglements,b&=d;0<b;)c=31-ta(b),e=1<<c,d|=a[c],b&=~e;return d}function sj(a,b){switch(a){case 1:case 2:case 4:return b+250;case 8:case 16:case 32:case 64:case 128:case 256:case 512:case 1024:case 2048:case 4096:case 8192:case 16384:case 32768:case 65536:case 131072:case 262144:case 524288:case 1048576:case 2097152:return b+5E3;case 4194304:case 8388608:case 16777216:case 33554432:case 67108864:return-1;
case 134217728:case 268435456:case 536870912:case 1073741824:return-1;default:return-1}}function tj(a,b){for(var c=a.suspendedLanes,d=a.pingedLanes,e=a.expirationTimes,f=a.pendingLanes;0<f;){var g=31-ta(f),h=1<<g,k=e[g];if(-1===k){if(0===(h&c)||0!==(h&d))e[g]=sj(h,b)}else k<=b&&(a.expiredLanes|=h);f&=~h}}function ve(a){a=a.pendingLanes&-1073741825;return 0!==a?a:a&1073741824?1073741824:0}function Dg(){var a=Wc;Wc<<=1;0===(Wc&4194240)&&(Wc=64);return a}function we(a){for(var b=[],c=0;31>c;c++)b.push(a);
return b}function ic(a,b,c){a.pendingLanes|=b;536870912!==b&&(a.suspendedLanes=0,a.pingedLanes=0);a=a.eventTimes;b=31-ta(b);a[b]=c}function uj(a,b){var c=a.pendingLanes&~b;a.pendingLanes=b;a.suspendedLanes=0;a.pingedLanes=0;a.expiredLanes&=b;a.mutableReadLanes&=b;a.entangledLanes&=b;b=a.entanglements;var d=a.eventTimes;for(a=a.expirationTimes;0<c;){var e=31-ta(c),f=1<<e;b[e]=0;d[e]=-1;a[e]=-1;c&=~f}}function xe(a,b){var c=a.entangledLanes|=b;for(a=a.entanglements;c;){var d=31-ta(c),e=1<<d;e&b|a[d]&
b&&(a[d]|=b);c&=~e}}function Eg(a){a&=-a;return 1<a?4<a?0!==(a&268435455)?16:536870912:4:1}function Fg(a,b){switch(a){case "focusin":case "focusout":Va=null;break;case "dragenter":case "dragleave":Wa=null;break;case "mouseover":case "mouseout":Xa=null;break;case "pointerover":case "pointerout":jc.delete(b.pointerId);break;case "gotpointercapture":case "lostpointercapture":kc.delete(b.pointerId)}}function lc(a,b,c,d,e,f){if(null===a||a.nativeEvent!==f)return a={blockedOn:b,domEventName:c,eventSystemFlags:d,
nativeEvent:f,targetContainers:[e]},null!==b&&(b=ec(b),null!==b&&Gg(b)),a;a.eventSystemFlags|=d;b=a.targetContainers;null!==e&&-1===b.indexOf(e)&&b.push(e);return a}function vj(a,b,c,d,e){switch(b){case "focusin":return Va=lc(Va,a,b,c,d,e),!0;case "dragenter":return Wa=lc(Wa,a,b,c,d,e),!0;case "mouseover":return Xa=lc(Xa,a,b,c,d,e),!0;case "pointerover":var f=e.pointerId;jc.set(f,lc(jc.get(f)||null,a,b,c,d,e));return!0;case "gotpointercapture":return f=e.pointerId,kc.set(f,lc(kc.get(f)||null,a,b,
c,d,e)),!0}return!1}function Hg(a){var b=ob(a.target);if(null!==b){var c=nb(b);if(null!==c)if(b=c.tag,13===b){if(b=zg(c),null!==b){a.blockedOn=b;wj(a.priority,function(){xj(c)});return}}else if(3===b&&c.stateNode.current.memoizedState.isDehydrated){a.blockedOn=3===c.tag?c.stateNode.containerInfo:null;return}}a.blockedOn=null}function Xc(a){if(null!==a.blockedOn)return!1;for(var b=a.targetContainers;0<b.length;){var c=ye(a.domEventName,a.eventSystemFlags,b[0],a.nativeEvent);if(null===c){c=a.nativeEvent;
var d=new c.constructor(c.type,c);ze=d;c.target.dispatchEvent(d);ze=null}else return b=ec(c),null!==b&&Gg(b),a.blockedOn=c,!1;b.shift()}return!0}function Ig(a,b,c){Xc(a)&&c.delete(b)}function yj(){Ae=!1;null!==Va&&Xc(Va)&&(Va=null);null!==Wa&&Xc(Wa)&&(Wa=null);null!==Xa&&Xc(Xa)&&(Xa=null);jc.forEach(Ig);kc.forEach(Ig)}function mc(a,b){a.blockedOn===b&&(a.blockedOn=null,Ae||(Ae=!0,Jg(Kg,yj)))}function nc(a){if(0<Yc.length){mc(Yc[0],a);for(var b=1;b<Yc.length;b++){var c=Yc[b];c.blockedOn===a&&(c.blockedOn=
null)}}null!==Va&&mc(Va,a);null!==Wa&&mc(Wa,a);null!==Xa&&mc(Xa,a);b=function(b){return mc(b,a)};jc.forEach(b);kc.forEach(b);for(b=0;b<Ya.length;b++)c=Ya[b],c.blockedOn===a&&(c.blockedOn=null);for(;0<Ya.length&&(b=Ya[0],null===b.blockedOn);)Hg(b),null===b.blockedOn&&Ya.shift()}function zj(a,b,c,d){var e=z,f=Gb.transition;Gb.transition=null;try{z=1,Be(a,b,c,d)}finally{z=e,Gb.transition=f}}function Aj(a,b,c,d){var e=z,f=Gb.transition;Gb.transition=null;try{z=4,Be(a,b,c,d)}finally{z=e,Gb.transition=
f}}function Be(a,b,c,d){if(Zc){var e=ye(a,b,c,d);if(null===e)Ce(a,b,d,$c,c),Fg(a,d);else if(vj(e,a,b,c,d))d.stopPropagation();else if(Fg(a,d),b&4&&-1<Bj.indexOf(a)){for(;null!==e;){var f=ec(e);null!==f&&Cj(f);f=ye(a,b,c,d);null===f&&Ce(a,b,d,$c,c);if(f===e)break;e=f}null!==e&&d.stopPropagation()}else Ce(a,b,d,null,c)}}function ye(a,b,c,d){$c=null;a=re(d);a=ob(a);if(null!==a)if(b=nb(a),null===b)a=null;else if(c=b.tag,13===c){a=zg(b);if(null!==a)return a;a=null}else if(3===c){if(b.stateNode.current.memoizedState.isDehydrated)return 3===
b.tag?b.stateNode.containerInfo:null;a=null}else b!==a&&(a=null);$c=a;return null}function Lg(a){switch(a){case "cancel":case "click":case "close":case "contextmenu":case "copy":case "cut":case "auxclick":case "dblclick":case "dragend":case "dragstart":case "drop":case "focusin":case "focusout":case "input":case "invalid":case "keydown":case "keypress":case "keyup":case "mousedown":case "mouseup":case "paste":case "pause":case "play":case "pointercancel":case "pointerdown":case "pointerup":case "ratechange":case "reset":case "resize":case "seeked":case "submit":case "touchcancel":case "touchend":case "touchstart":case "volumechange":case "change":case "selectionchange":case "textInput":case "compositionstart":case "compositionend":case "compositionupdate":case "beforeblur":case "afterblur":case "beforeinput":case "blur":case "fullscreenchange":case "focus":case "hashchange":case "popstate":case "select":case "selectstart":return 1;
case "drag":case "dragenter":case "dragexit":case "dragleave":case "dragover":case "mousemove":case "mouseout":case "mouseover":case "pointermove":case "pointerout":case "pointerover":case "scroll":case "toggle":case "touchmove":case "wheel":case "mouseenter":case "mouseleave":case "pointerenter":case "pointerleave":return 4;case "message":switch(Dj()){case De:return 1;case Mg:return 4;case ad:case Ej:return 16;case Ng:return 536870912;default:return 16}default:return 16}}function Og(){if(bd)return bd;
var a,b=Ee,c=b.length,d,e="value"in Za?Za.value:Za.textContent,f=e.length;for(a=0;a<c&&b[a]===e[a];a++);var g=c-a;for(d=1;d<=g&&b[c-d]===e[f-d];d++);return bd=e.slice(a,1<d?1-d:void 0)}function cd(a){var b=a.keyCode;"charCode"in a?(a=a.charCode,0===a&&13===b&&(a=13)):a=b;10===a&&(a=13);return 32<=a||13===a?a:0}function dd(){return!0}function Pg(){return!1}function ka(a){function b(b,d,e,f,g){this._reactName=b;this._targetInst=e;this.type=d;this.nativeEvent=f;this.target=g;this.currentTarget=null;
for(var c in a)a.hasOwnProperty(c)&&(b=a[c],this[c]=b?b(f):f[c]);this.isDefaultPrevented=(null!=f.defaultPrevented?f.defaultPrevented:!1===f.returnValue)?dd:Pg;this.isPropagationStopped=Pg;return this}E(b.prototype,{preventDefault:function(){this.defaultPrevented=!0;var a=this.nativeEvent;a&&(a.preventDefault?a.preventDefault():"unknown"!==typeof a.returnValue&&(a.returnValue=!1),this.isDefaultPrevented=dd)},stopPropagation:function(){var a=this.nativeEvent;a&&(a.stopPropagation?a.stopPropagation():
"unknown"!==typeof a.cancelBubble&&(a.cancelBubble=!0),this.isPropagationStopped=dd)},persist:function(){},isPersistent:dd});return b}function Fj(a){var b=this.nativeEvent;return b.getModifierState?b.getModifierState(a):(a=Gj[a])?!!b[a]:!1}function Fe(a){return Fj}function Qg(a,b){switch(a){case "keyup":return-1!==Hj.indexOf(b.keyCode);case "keydown":return 229!==b.keyCode;case "keypress":case "mousedown":case "focusout":return!0;default:return!1}}function Rg(a){a=a.detail;return"object"===typeof a&&
"data"in a?a.data:null}function Ij(a,b){switch(a){case "compositionend":return Rg(b);case "keypress":if(32!==b.which)return null;Sg=!0;return Tg;case "textInput":return a=b.data,a===Tg&&Sg?null:a;default:return null}}function Jj(a,b){if(Hb)return"compositionend"===a||!Ge&&Qg(a,b)?(a=Og(),bd=Ee=Za=null,Hb=!1,a):null;switch(a){case "paste":return null;case "keypress":if(!(b.ctrlKey||b.altKey||b.metaKey)||b.ctrlKey&&b.altKey){if(b.char&&1<b.char.length)return b.char;if(b.which)return String.fromCharCode(b.which)}return null;
case "compositionend":return Ug&&"ko"!==b.locale?null:b.data;default:return null}}function Vg(a){var b=a&&a.nodeName&&a.nodeName.toLowerCase();return"input"===b?!!Kj[a.type]:"textarea"===b?!0:!1}function Lj(a){if(!Ia)return!1;a="on"+a;var b=a in document;b||(b=document.createElement("div"),b.setAttribute(a,"return;"),b="function"===typeof b[a]);return b}function Wg(a,b,c,d){ug(d);b=ed(b,"onChange");0<b.length&&(c=new He("onChange","change",null,c,d),a.push({event:c,listeners:b}))}function Mj(a){Xg(a,
0)}function fd(a){var b=Ib(a);if(jg(b))return a}function Nj(a,b){if("change"===a)return b}function Yg(){oc&&(oc.detachEvent("onpropertychange",Zg),pc=oc=null)}function Zg(a){if("value"===a.propertyName&&fd(pc)){var b=[];Wg(b,pc,a,re(a));wg(Mj,b)}}function Oj(a,b,c){"focusin"===a?(Yg(),oc=b,pc=c,oc.attachEvent("onpropertychange",Zg)):"focusout"===a&&Yg()}function Pj(a,b){if("selectionchange"===a||"keyup"===a||"keydown"===a)return fd(pc)}function Qj(a,b){if("click"===a)return fd(b)}function Rj(a,b){if("input"===
a||"change"===a)return fd(b)}function Sj(a,b){return a===b&&(0!==a||1/a===1/b)||a!==a&&b!==b}function qc(a,b){if(ua(a,b))return!0;if("object"!==typeof a||null===a||"object"!==typeof b||null===b)return!1;var c=Object.keys(a),d=Object.keys(b);if(c.length!==d.length)return!1;for(d=0;d<c.length;d++){var e=c[d];if(!Zd.call(b,e)||!ua(a[e],b[e]))return!1}return!0}function $g(a){for(;a&&a.firstChild;)a=a.firstChild;return a}function ah(a,b){var c=$g(a);a=0;for(var d;c;){if(3===c.nodeType){d=a+c.textContent.length;
if(a<=b&&d>=b)return{node:c,offset:b-a};a=d}a:{for(;c;){if(c.nextSibling){c=c.nextSibling;break a}c=c.parentNode}c=void 0}c=$g(c)}}function bh(a,b){return a&&b?a===b?!0:a&&3===a.nodeType?!1:b&&3===b.nodeType?bh(a,b.parentNode):"contains"in a?a.contains(b):a.compareDocumentPosition?!!(a.compareDocumentPosition(b)&16):!1:!1}function ch(){for(var a=window,b=Qc();b instanceof a.HTMLIFrameElement;){try{var c="string"===typeof b.contentWindow.location.href}catch(d){c=!1}if(c)a=b.contentWindow;else break;
b=Qc(a.document)}return b}function Ie(a){var b=a&&a.nodeName&&a.nodeName.toLowerCase();return b&&("input"===b&&("text"===a.type||"search"===a.type||"tel"===a.type||"url"===a.type||"password"===a.type)||"textarea"===b||"true"===a.contentEditable)}function Tj(a){var b=ch(),c=a.focusedElem,d=a.selectionRange;if(b!==c&&c&&c.ownerDocument&&bh(c.ownerDocument.documentElement,c)){if(null!==d&&Ie(c))if(b=d.start,a=d.end,void 0===a&&(a=b),"selectionStart"in c)c.selectionStart=b,c.selectionEnd=Math.min(a,c.value.length);
else if(a=(b=c.ownerDocument||document)&&b.defaultView||window,a.getSelection){a=a.getSelection();var e=c.textContent.length,f=Math.min(d.start,e);d=void 0===d.end?f:Math.min(d.end,e);!a.extend&&f>d&&(e=d,d=f,f=e);e=ah(c,f);var g=ah(c,d);e&&g&&(1!==a.rangeCount||a.anchorNode!==e.node||a.anchorOffset!==e.offset||a.focusNode!==g.node||a.focusOffset!==g.offset)&&(b=b.createRange(),b.setStart(e.node,e.offset),a.removeAllRanges(),f>d?(a.addRange(b),a.extend(g.node,g.offset)):(b.setEnd(g.node,g.offset),
a.addRange(b)))}b=[];for(a=c;a=a.parentNode;)1===a.nodeType&&b.push({element:a,left:a.scrollLeft,top:a.scrollTop});"function"===typeof c.focus&&c.focus();for(c=0;c<b.length;c++)a=b[c],a.element.scrollLeft=a.left,a.element.scrollTop=a.top}}function dh(a,b,c){var d=c.window===c?c.document:9===c.nodeType?c:c.ownerDocument;Je||null==Jb||Jb!==Qc(d)||(d=Jb,"selectionStart"in d&&Ie(d)?d={start:d.selectionStart,end:d.selectionEnd}:(d=(d.ownerDocument&&d.ownerDocument.defaultView||window).getSelection(),d=
{anchorNode:d.anchorNode,anchorOffset:d.anchorOffset,focusNode:d.focusNode,focusOffset:d.focusOffset}),rc&&qc(rc,d)||(rc=d,d=ed(Ke,"onSelect"),0<d.length&&(b=new He("onSelect","select",null,b,c),a.push({event:b,listeners:d}),b.target=Jb)))}function gd(a,b){var c={};c[a.toLowerCase()]=b.toLowerCase();c["Webkit"+a]="webkit"+b;c["Moz"+a]="moz"+b;return c}function hd(a){if(Le[a])return Le[a];if(!Kb[a])return a;var b=Kb[a],c;for(c in b)if(b.hasOwnProperty(c)&&c in eh)return Le[a]=b[c];return a}function $a(a,
b){fh.set(a,b);mb(b,[a])}function gh(a,b,c){var d=a.type||"unknown-event";a.currentTarget=c;mj(d,b,void 0,a);a.currentTarget=null}function Xg(a,b){b=0!==(b&4);for(var c=0;c<a.length;c++){var d=a[c],e=d.event;d=d.listeners;a:{var f=void 0;if(b)for(var g=d.length-1;0<=g;g--){var h=d[g],k=h.instance,n=h.currentTarget;h=h.listener;if(k!==f&&e.isPropagationStopped())break a;gh(e,h,n);f=k}else for(g=0;g<d.length;g++){h=d[g];k=h.instance;n=h.currentTarget;h=h.listener;if(k!==f&&e.isPropagationStopped())break a;
gh(e,h,n);f=k}}}if(Tc)throw a=ue,Tc=!1,ue=null,a;}function B(a,b){var c=b[Me];void 0===c&&(c=b[Me]=new Set);var d=a+"__bubble";c.has(d)||(hh(b,a,2,!1),c.add(d))}function Ne(a,b,c){var d=0;b&&(d|=4);hh(c,a,d,b)}function sc(a){if(!a[id]){a[id]=!0;cg.forEach(function(b){"selectionchange"!==b&&(Uj.has(b)||Ne(b,!1,a),Ne(b,!0,a))});var b=9===a.nodeType?a:a.ownerDocument;null===b||b[id]||(b[id]=!0,Ne("selectionchange",!1,b))}}function hh(a,b,c,d,e){switch(Lg(b)){case 1:e=zj;break;case 4:e=Aj;break;default:e=
Be}c=e.bind(null,b,c,a);e=void 0;!Oe||"touchstart"!==b&&"touchmove"!==b&&"wheel"!==b||(e=!0);d?void 0!==e?a.addEventListener(b,c,{capture:!0,passive:e}):a.addEventListener(b,c,!0):void 0!==e?a.addEventListener(b,c,{passive:e}):a.addEventListener(b,c,!1)}function Ce(a,b,c,d,e){var f=d;if(0===(b&1)&&0===(b&2)&&null!==d)a:for(;;){if(null===d)return;var g=d.tag;if(3===g||4===g){var h=d.stateNode.containerInfo;if(h===e||8===h.nodeType&&h.parentNode===e)break;if(4===g)for(g=d.return;null!==g;){var k=g.tag;
if(3===k||4===k)if(k=g.stateNode.containerInfo,k===e||8===k.nodeType&&k.parentNode===e)return;g=g.return}for(;null!==h;){g=ob(h);if(null===g)return;k=g.tag;if(5===k||6===k){d=f=g;continue a}h=h.parentNode}}d=d.return}wg(function(){var d=f,e=re(c),g=[];a:{var h=fh.get(a);if(void 0!==h){var k=He,m=a;switch(a){case "keypress":if(0===cd(c))break a;case "keydown":case "keyup":k=Vj;break;case "focusin":m="focus";k=Pe;break;case "focusout":m="blur";k=Pe;break;case "beforeblur":case "afterblur":k=Pe;break;
case "click":if(2===c.button)break a;case "auxclick":case "dblclick":case "mousedown":case "mousemove":case "mouseup":case "mouseout":case "mouseover":case "contextmenu":k=ih;break;case "drag":case "dragend":case "dragenter":case "dragexit":case "dragleave":case "dragover":case "dragstart":case "drop":k=Wj;break;case "touchcancel":case "touchend":case "touchmove":case "touchstart":k=Xj;break;case jh:case kh:case lh:k=Yj;break;case mh:k=Zj;break;case "scroll":k=ak;break;case "wheel":k=bk;break;case "copy":case "cut":case "paste":k=
ck;break;case "gotpointercapture":case "lostpointercapture":case "pointercancel":case "pointerdown":case "pointermove":case "pointerout":case "pointerover":case "pointerup":k=nh}var l=0!==(b&4),p=!l&&"scroll"===a,w=l?null!==h?h+"Capture":null:h;l=[];for(var A=d,t;null!==A;){t=A;var M=t.stateNode;5===t.tag&&null!==M&&(t=M,null!==w&&(M=fc(A,w),null!=M&&l.push(tc(A,M,t))));if(p)break;A=A.return}0<l.length&&(h=new k(h,m,null,c,e),g.push({event:h,listeners:l}))}}if(0===(b&7)){a:{h="mouseover"===a||"pointerover"===
a;k="mouseout"===a||"pointerout"===a;if(h&&c!==ze&&(m=c.relatedTarget||c.fromElement)&&(ob(m)||m[Ja]))break a;if(k||h){h=e.window===e?e:(h=e.ownerDocument)?h.defaultView||h.parentWindow:window;if(k){if(m=c.relatedTarget||c.toElement,k=d,m=m?ob(m):null,null!==m&&(p=nb(m),m!==p||5!==m.tag&&6!==m.tag))m=null}else k=null,m=d;if(k!==m){l=ih;M="onMouseLeave";w="onMouseEnter";A="mouse";if("pointerout"===a||"pointerover"===a)l=nh,M="onPointerLeave",w="onPointerEnter",A="pointer";p=null==k?h:Ib(k);t=null==
m?h:Ib(m);h=new l(M,A+"leave",k,c,e);h.target=p;h.relatedTarget=t;M=null;ob(e)===d&&(l=new l(w,A+"enter",m,c,e),l.target=t,l.relatedTarget=p,M=l);p=M;if(k&&m)b:{l=k;w=m;A=0;for(t=l;t;t=Lb(t))A++;t=0;for(M=w;M;M=Lb(M))t++;for(;0<A-t;)l=Lb(l),A--;for(;0<t-A;)w=Lb(w),t--;for(;A--;){if(l===w||null!==w&&l===w.alternate)break b;l=Lb(l);w=Lb(w)}l=null}else l=null;null!==k&&oh(g,h,k,l,!1);null!==m&&null!==p&&oh(g,p,m,l,!0)}}}a:{h=d?Ib(d):window;k=h.nodeName&&h.nodeName.toLowerCase();if("select"===k||"input"===
k&&"file"===h.type)var ma=Nj;else if(Vg(h))if(ph)ma=Rj;else{ma=Pj;var va=Oj}else(k=h.nodeName)&&"input"===k.toLowerCase()&&("checkbox"===h.type||"radio"===h.type)&&(ma=Qj);if(ma&&(ma=ma(a,d))){Wg(g,ma,c,e);break a}va&&va(a,h,d);"focusout"===a&&(va=h._wrapperState)&&va.controlled&&"number"===h.type&&me(h,"number",h.value)}va=d?Ib(d):window;switch(a){case "focusin":if(Vg(va)||"true"===va.contentEditable)Jb=va,Ke=d,rc=null;break;case "focusout":rc=Ke=Jb=null;break;case "mousedown":Je=!0;break;case "contextmenu":case "mouseup":case "dragend":Je=
!1;dh(g,c,e);break;case "selectionchange":if(dk)break;case "keydown":case "keyup":dh(g,c,e)}var ab;if(Ge)b:{switch(a){case "compositionstart":var da="onCompositionStart";break b;case "compositionend":da="onCompositionEnd";break b;case "compositionupdate":da="onCompositionUpdate";break b}da=void 0}else Hb?Qg(a,c)&&(da="onCompositionEnd"):"keydown"===a&&229===c.keyCode&&(da="onCompositionStart");da&&(Ug&&"ko"!==c.locale&&(Hb||"onCompositionStart"!==da?"onCompositionEnd"===da&&Hb&&(ab=Og()):(Za=e,Ee=
"value"in Za?Za.value:Za.textContent,Hb=!0)),va=ed(d,da),0<va.length&&(da=new qh(da,a,null,c,e),g.push({event:da,listeners:va}),ab?da.data=ab:(ab=Rg(c),null!==ab&&(da.data=ab))));if(ab=ek?Ij(a,c):Jj(a,c))d=ed(d,"onBeforeInput"),0<d.length&&(e=new fk("onBeforeInput","beforeinput",null,c,e),g.push({event:e,listeners:d}),e.data=ab)}Xg(g,b)})}function tc(a,b,c){return{instance:a,listener:b,currentTarget:c}}function ed(a,b){for(var c=b+"Capture",d=[];null!==a;){var e=a,f=e.stateNode;5===e.tag&&null!==
f&&(e=f,f=fc(a,c),null!=f&&d.unshift(tc(a,f,e)),f=fc(a,b),null!=f&&d.push(tc(a,f,e)));a=a.return}return d}function Lb(a){if(null===a)return null;do a=a.return;while(a&&5!==a.tag);return a?a:null}function oh(a,b,c,d,e){for(var f=b._reactName,g=[];null!==c&&c!==d;){var h=c,k=h.alternate,n=h.stateNode;if(null!==k&&k===d)break;5===h.tag&&null!==n&&(h=n,e?(k=fc(c,f),null!=k&&g.unshift(tc(c,k,h))):e||(k=fc(c,f),null!=k&&g.push(tc(c,k,h))));c=c.return}0!==g.length&&a.push({event:b,listeners:g})}function rh(a){return("string"===
typeof a?a:""+a).replace(gk,"\n").replace(hk,"")}function jd(a,b,c,d){b=rh(b);if(rh(a)!==b&&c)throw Error(m(425));}function kd(){}function Qe(a,b){return"textarea"===a||"noscript"===a||"string"===typeof b.children||"number"===typeof b.children||"object"===typeof b.dangerouslySetInnerHTML&&null!==b.dangerouslySetInnerHTML&&null!=b.dangerouslySetInnerHTML.__html}function ik(a){setTimeout(function(){throw a;})}function Re(a,b){var c=b,d=0;do{var e=c.nextSibling;a.removeChild(c);if(e&&8===e.nodeType)if(c=
e.data,"/$"===c){if(0===d){a.removeChild(e);nc(b);return}d--}else"$"!==c&&"$?"!==c&&"$!"!==c||d++;c=e}while(c);nc(b)}function Ka(a){for(;null!=a;a=a.nextSibling){var b=a.nodeType;if(1===b||3===b)break;if(8===b){b=a.data;if("$"===b||"$!"===b||"$?"===b)break;if("/$"===b)return null}}return a}function sh(a){a=a.previousSibling;for(var b=0;a;){if(8===a.nodeType){var c=a.data;if("$"===c||"$!"===c||"$?"===c){if(0===b)return a;b--}else"/$"===c&&b++}a=a.previousSibling}return null}function ob(a){var b=a[Da];
if(b)return b;for(var c=a.parentNode;c;){if(b=c[Ja]||c[Da]){c=b.alternate;if(null!==b.child||null!==c&&null!==c.child)for(a=sh(a);null!==a;){if(c=a[Da])return c;a=sh(a)}return b}a=c;c=a.parentNode}return null}function ec(a){a=a[Da]||a[Ja];return!a||5!==a.tag&&6!==a.tag&&13!==a.tag&&3!==a.tag?null:a}function Ib(a){if(5===a.tag||6===a.tag)return a.stateNode;throw Error(m(33));}function Rc(a){return a[uc]||null}function bb(a){return{current:a}}function v(a,b){0>Mb||(a.current=Se[Mb],Se[Mb]=null,Mb--)}
function y(a,b,c){Mb++;Se[Mb]=a.current;a.current=b}function Nb(a,b){var c=a.type.contextTypes;if(!c)return cb;var d=a.stateNode;if(d&&d.__reactInternalMemoizedUnmaskedChildContext===b)return d.__reactInternalMemoizedMaskedChildContext;var e={},f;for(f in c)e[f]=b[f];d&&(a=a.stateNode,a.__reactInternalMemoizedUnmaskedChildContext=b,a.__reactInternalMemoizedMaskedChildContext=e);return e}function ea(a){a=a.childContextTypes;return null!==a&&void 0!==a}function th(a,b,c){if(J.current!==cb)throw Error(m(168));
y(J,b);y(S,c)}function uh(a,b,c){var d=a.stateNode;b=b.childContextTypes;if("function"!==typeof d.getChildContext)return c;d=d.getChildContext();for(var e in d)if(!(e in b))throw Error(m(108,gj(a)||"Unknown",e));return E({},c,d)}function ld(a){a=(a=a.stateNode)&&a.__reactInternalMemoizedMergedChildContext||cb;pb=J.current;y(J,a);y(S,S.current);return!0}function vh(a,b,c){var d=a.stateNode;if(!d)throw Error(m(169));c?(a=uh(a,b,pb),d.__reactInternalMemoizedMergedChildContext=a,v(S),v(J),y(J,a)):v(S);
y(S,c)}function wh(a){null===La?La=[a]:La.push(a)}function jk(a){md=!0;wh(a)}function db(){if(!Te&&null!==La){Te=!0;var a=0,b=z;try{var c=La;for(z=1;a<c.length;a++){var d=c[a];do d=d(!0);while(null!==d)}La=null;md=!1}catch(e){throw null!==La&&(La=La.slice(a+1)),xh(De,db),e;}finally{z=b,Te=!1}}return null}function qb(a,b){Ob[Pb++]=nd;Ob[Pb++]=od;od=a;nd=b}function yh(a,b,c){na[oa++]=Ma;na[oa++]=Na;na[oa++]=rb;rb=a;var d=Ma;a=Na;var e=32-ta(d)-1;d&=~(1<<e);c+=1;var f=32-ta(b)+e;if(30<f){var g=e-e%5;
f=(d&(1<<g)-1).toString(32);d>>=g;e-=g;Ma=1<<32-ta(b)+e|c<<e|d;Na=f+a}else Ma=1<<f|c<<e|d,Na=a}function Ue(a){null!==a.return&&(qb(a,1),yh(a,1,0))}function Ve(a){for(;a===od;)od=Ob[--Pb],Ob[Pb]=null,nd=Ob[--Pb],Ob[Pb]=null;for(;a===rb;)rb=na[--oa],na[oa]=null,Na=na[--oa],na[oa]=null,Ma=na[--oa],na[oa]=null}function zh(a,b){var c=pa(5,null,null,0);c.elementType="DELETED";c.stateNode=b;c.return=a;b=a.deletions;null===b?(a.deletions=[c],a.flags|=16):b.push(c)}function Ah(a,b){switch(a.tag){case 5:var c=
a.type;b=1!==b.nodeType||c.toLowerCase()!==b.nodeName.toLowerCase()?null:b;return null!==b?(a.stateNode=b,la=a,fa=Ka(b.firstChild),!0):!1;case 6:return b=""===a.pendingProps||3!==b.nodeType?null:b,null!==b?(a.stateNode=b,la=a,fa=null,!0):!1;case 13:return b=8!==b.nodeType?null:b,null!==b?(c=null!==rb?{id:Ma,overflow:Na}:null,a.memoizedState={dehydrated:b,treeContext:c,retryLane:1073741824},c=pa(18,null,null,0),c.stateNode=b,c.return=a,a.child=c,la=a,fa=null,!0):!1;default:return!1}}function We(a){return 0!==
(a.mode&1)&&0===(a.flags&128)}function Xe(a){if(D){var b=fa;if(b){var c=b;if(!Ah(a,b)){if(We(a))throw Error(m(418));b=Ka(c.nextSibling);var d=la;b&&Ah(a,b)?zh(d,c):(a.flags=a.flags&-4097|2,D=!1,la=a)}}else{if(We(a))throw Error(m(418));a.flags=a.flags&-4097|2;D=!1;la=a}}}function Bh(a){for(a=a.return;null!==a&&5!==a.tag&&3!==a.tag&&13!==a.tag;)a=a.return;la=a}function pd(a){if(a!==la)return!1;if(!D)return Bh(a),D=!0,!1;var b;(b=3!==a.tag)&&!(b=5!==a.tag)&&(b=a.type,b="head"!==b&&"body"!==b&&!Qe(a.type,
a.memoizedProps));if(b&&(b=fa)){if(We(a)){for(a=fa;a;)a=Ka(a.nextSibling);throw Error(m(418));}for(;b;)zh(a,b),b=Ka(b.nextSibling)}Bh(a);if(13===a.tag){a=a.memoizedState;a=null!==a?a.dehydrated:null;if(!a)throw Error(m(317));a:{a=a.nextSibling;for(b=0;a;){if(8===a.nodeType){var c=a.data;if("/$"===c){if(0===b){fa=Ka(a.nextSibling);break a}b--}else"$"!==c&&"$!"!==c&&"$?"!==c||b++}a=a.nextSibling}fa=null}}else fa=la?Ka(a.stateNode.nextSibling):null;return!0}function Qb(){fa=la=null;D=!1}function Ye(a){null===
wa?wa=[a]:wa.push(a)}function vc(a,b,c){a=c.ref;if(null!==a&&"function"!==typeof a&&"object"!==typeof a){if(c._owner){c=c._owner;if(c){if(1!==c.tag)throw Error(m(309));var d=c.stateNode}if(!d)throw Error(m(147,a));var e=d,f=""+a;if(null!==b&&null!==b.ref&&"function"===typeof b.ref&&b.ref._stringRef===f)return b.ref;b=function(a){var b=e.refs;null===a?delete b[f]:b[f]=a};b._stringRef=f;return b}if("string"!==typeof a)throw Error(m(284));if(!c._owner)throw Error(m(290,a));}return a}function qd(a,b){a=
Object.prototype.toString.call(b);throw Error(m(31,"[object Object]"===a?"object with keys {"+Object.keys(b).join(", ")+"}":a));}function Ch(a){var b=a._init;return b(a._payload)}function Dh(a){function b(b,c){if(a){var d=b.deletions;null===d?(b.deletions=[c],b.flags|=16):d.push(c)}}function c(c,d){if(!a)return null;for(;null!==d;)b(c,d),d=d.sibling;return null}function d(a,b){for(a=new Map;null!==b;)null!==b.key?a.set(b.key,b):a.set(b.index,b),b=b.sibling;return a}function e(a,b){a=eb(a,b);a.index=
0;a.sibling=null;return a}function f(b,c,d){b.index=d;if(!a)return b.flags|=1048576,c;d=b.alternate;if(null!==d)return d=d.index,d<c?(b.flags|=2,c):d;b.flags|=2;return c}function g(b){a&&null===b.alternate&&(b.flags|=2);return b}function h(a,b,c,d){if(null===b||6!==b.tag)return b=Ze(c,a.mode,d),b.return=a,b;b=e(b,c);b.return=a;return b}function k(a,b,c,d){var f=c.type;if(f===Bb)return l(a,b,c.props.children,d,c.key);if(null!==b&&(b.elementType===f||"object"===typeof f&&null!==f&&f.$$typeof===Ta&&
Ch(f)===b.type))return d=e(b,c.props),d.ref=vc(a,b,c),d.return=a,d;d=rd(c.type,c.key,c.props,null,a.mode,d);d.ref=vc(a,b,c);d.return=a;return d}function n(a,b,c,d){if(null===b||4!==b.tag||b.stateNode.containerInfo!==c.containerInfo||b.stateNode.implementation!==c.implementation)return b=$e(c,a.mode,d),b.return=a,b;b=e(b,c.children||[]);b.return=a;return b}function l(a,b,c,d,f){if(null===b||7!==b.tag)return b=sb(c,a.mode,d,f),b.return=a,b;b=e(b,c);b.return=a;return b}function u(a,b,c){if("string"===
typeof b&&""!==b||"number"===typeof b)return b=Ze(""+b,a.mode,c),b.return=a,b;if("object"===typeof b&&null!==b){switch(b.$$typeof){case sd:return c=rd(b.type,b.key,b.props,null,a.mode,c),c.ref=vc(a,null,b),c.return=a,c;case Cb:return b=$e(b,a.mode,c),b.return=a,b;case Ta:var d=b._init;return u(a,d(b._payload),c)}if(cc(b)||ac(b))return b=sb(b,a.mode,c,null),b.return=a,b;qd(a,b)}return null}function r(a,b,c,d){var e=null!==b?b.key:null;if("string"===typeof c&&""!==c||"number"===typeof c)return null!==
e?null:h(a,b,""+c,d);if("object"===typeof c&&null!==c){switch(c.$$typeof){case sd:return c.key===e?k(a,b,c,d):null;case Cb:return c.key===e?n(a,b,c,d):null;case Ta:return e=c._init,r(a,b,e(c._payload),d)}if(cc(c)||ac(c))return null!==e?null:l(a,b,c,d,null);qd(a,c)}return null}function p(a,b,c,d,e){if("string"===typeof d&&""!==d||"number"===typeof d)return a=a.get(c)||null,h(b,a,""+d,e);if("object"===typeof d&&null!==d){switch(d.$$typeof){case sd:return a=a.get(null===d.key?c:d.key)||null,k(b,a,d,
e);case Cb:return a=a.get(null===d.key?c:d.key)||null,n(b,a,d,e);case Ta:var f=d._init;return p(a,b,c,f(d._payload),e)}if(cc(d)||ac(d))return a=a.get(c)||null,l(b,a,d,e,null);qd(b,d)}return null}function x(e,g,h,k){for(var n=null,m=null,l=g,t=g=0,q=null;null!==l&&t<h.length;t++){l.index>t?(q=l,l=null):q=l.sibling;var A=r(e,l,h[t],k);if(null===A){null===l&&(l=q);break}a&&l&&null===A.alternate&&b(e,l);g=f(A,g,t);null===m?n=A:m.sibling=A;m=A;l=q}if(t===h.length)return c(e,l),D&&qb(e,t),n;if(null===l){for(;t<
h.length;t++)l=u(e,h[t],k),null!==l&&(g=f(l,g,t),null===m?n=l:m.sibling=l,m=l);D&&qb(e,t);return n}for(l=d(e,l);t<h.length;t++)q=p(l,e,t,h[t],k),null!==q&&(a&&null!==q.alternate&&l.delete(null===q.key?t:q.key),g=f(q,g,t),null===m?n=q:m.sibling=q,m=q);a&&l.forEach(function(a){return b(e,a)});D&&qb(e,t);return n}function I(e,g,h,k){var n=ac(h);if("function"!==typeof n)throw Error(m(150));h=n.call(h);if(null==h)throw Error(m(151));for(var l=n=null,q=g,t=g=0,A=null,w=h.next();null!==q&&!w.done;t++,w=
h.next()){q.index>t?(A=q,q=null):A=q.sibling;var x=r(e,q,w.value,k);if(null===x){null===q&&(q=A);break}a&&q&&null===x.alternate&&b(e,q);g=f(x,g,t);null===l?n=x:l.sibling=x;l=x;q=A}if(w.done)return c(e,q),D&&qb(e,t),n;if(null===q){for(;!w.done;t++,w=h.next())w=u(e,w.value,k),null!==w&&(g=f(w,g,t),null===l?n=w:l.sibling=w,l=w);D&&qb(e,t);return n}for(q=d(e,q);!w.done;t++,w=h.next())w=p(q,e,t,w.value,k),null!==w&&(a&&null!==w.alternate&&q.delete(null===w.key?t:w.key),g=f(w,g,t),null===l?n=w:l.sibling=
w,l=w);a&&q.forEach(function(a){return b(e,a)});D&&qb(e,t);return n}function v(a,d,f,h){"object"===typeof f&&null!==f&&f.type===Bb&&null===f.key&&(f=f.props.children);if("object"===typeof f&&null!==f){switch(f.$$typeof){case sd:a:{for(var k=f.key,n=d;null!==n;){if(n.key===k){k=f.type;if(k===Bb){if(7===n.tag){c(a,n.sibling);d=e(n,f.props.children);d.return=a;a=d;break a}}else if(n.elementType===k||"object"===typeof k&&null!==k&&k.$$typeof===Ta&&Ch(k)===n.type){c(a,n.sibling);d=e(n,f.props);d.ref=vc(a,
n,f);d.return=a;a=d;break a}c(a,n);break}else b(a,n);n=n.sibling}f.type===Bb?(d=sb(f.props.children,a.mode,h,f.key),d.return=a,a=d):(h=rd(f.type,f.key,f.props,null,a.mode,h),h.ref=vc(a,d,f),h.return=a,a=h)}return g(a);case Cb:a:{for(n=f.key;null!==d;){if(d.key===n)if(4===d.tag&&d.stateNode.containerInfo===f.containerInfo&&d.stateNode.implementation===f.implementation){c(a,d.sibling);d=e(d,f.children||[]);d.return=a;a=d;break a}else{c(a,d);break}else b(a,d);d=d.sibling}d=$e(f,a.mode,h);d.return=a;
a=d}return g(a);case Ta:return n=f._init,v(a,d,n(f._payload),h)}if(cc(f))return x(a,d,f,h);if(ac(f))return I(a,d,f,h);qd(a,f)}return"string"===typeof f&&""!==f||"number"===typeof f?(f=""+f,null!==d&&6===d.tag?(c(a,d.sibling),d=e(d,f),d.return=a,a=d):(c(a,d),d=Ze(f,a.mode,h),d.return=a,a=d),g(a)):c(a,d)}return v}function af(){bf=Rb=td=null}function cf(a,b){b=ud.current;v(ud);a._currentValue=b}function df(a,b,c){for(;null!==a;){var d=a.alternate;(a.childLanes&b)!==b?(a.childLanes|=b,null!==d&&(d.childLanes|=
b)):null!==d&&(d.childLanes&b)!==b&&(d.childLanes|=b);if(a===c)break;a=a.return}}function Sb(a,b){td=a;bf=Rb=null;a=a.dependencies;null!==a&&null!==a.firstContext&&(0!==(a.lanes&b)&&(ha=!0),a.firstContext=null)}function qa(a){var b=a._currentValue;if(bf!==a)if(a={context:a,memoizedValue:b,next:null},null===Rb){if(null===td)throw Error(m(308));Rb=a;td.dependencies={lanes:0,firstContext:a}}else Rb=Rb.next=a;return b}function ef(a){null===tb?tb=[a]:tb.push(a)}function Eh(a,b,c,d){var e=b.interleaved;
null===e?(c.next=c,ef(b)):(c.next=e.next,e.next=c);b.interleaved=c;return Oa(a,d)}function Oa(a,b){a.lanes|=b;var c=a.alternate;null!==c&&(c.lanes|=b);c=a;for(a=a.return;null!==a;)a.childLanes|=b,c=a.alternate,null!==c&&(c.childLanes|=b),c=a,a=a.return;return 3===c.tag?c.stateNode:null}function ff(a){a.updateQueue={baseState:a.memoizedState,firstBaseUpdate:null,lastBaseUpdate:null,shared:{pending:null,interleaved:null,lanes:0},effects:null}}function Fh(a,b){a=a.updateQueue;b.updateQueue===a&&(b.updateQueue=
{baseState:a.baseState,firstBaseUpdate:a.firstBaseUpdate,lastBaseUpdate:a.lastBaseUpdate,shared:a.shared,effects:a.effects})}function Pa(a,b){return{eventTime:a,lane:b,tag:0,payload:null,callback:null,next:null}}function fb(a,b,c){var d=a.updateQueue;if(null===d)return null;d=d.shared;if(0!==(p&2)){var e=d.pending;null===e?b.next=b:(b.next=e.next,e.next=b);d.pending=b;return kk(a,c)}e=d.interleaved;null===e?(b.next=b,ef(d)):(b.next=e.next,e.next=b);d.interleaved=b;return Oa(a,c)}function vd(a,b,c){b=
b.updateQueue;if(null!==b&&(b=b.shared,0!==(c&4194240))){var d=b.lanes;d&=a.pendingLanes;c|=d;b.lanes=c;xe(a,c)}}function Gh(a,b){var c=a.updateQueue,d=a.alternate;if(null!==d&&(d=d.updateQueue,c===d)){var e=null,f=null;c=c.firstBaseUpdate;if(null!==c){do{var g={eventTime:c.eventTime,lane:c.lane,tag:c.tag,payload:c.payload,callback:c.callback,next:null};null===f?e=f=g:f=f.next=g;c=c.next}while(null!==c);null===f?e=f=b:f=f.next=b}else e=f=b;c={baseState:d.baseState,firstBaseUpdate:e,lastBaseUpdate:f,
shared:d.shared,effects:d.effects};a.updateQueue=c;return}a=c.lastBaseUpdate;null===a?c.firstBaseUpdate=b:a.next=b;c.lastBaseUpdate=b}function wd(a,b,c,d){var e=a.updateQueue;gb=!1;var f=e.firstBaseUpdate,g=e.lastBaseUpdate,h=e.shared.pending;if(null!==h){e.shared.pending=null;var k=h,n=k.next;k.next=null;null===g?f=n:g.next=n;g=k;var l=a.alternate;null!==l&&(l=l.updateQueue,h=l.lastBaseUpdate,h!==g&&(null===h?l.firstBaseUpdate=n:h.next=n,l.lastBaseUpdate=k))}if(null!==f){var m=e.baseState;g=0;l=
n=k=null;h=f;do{var r=h.lane,p=h.eventTime;if((d&r)===r){null!==l&&(l=l.next={eventTime:p,lane:0,tag:h.tag,payload:h.payload,callback:h.callback,next:null});a:{var x=a,v=h;r=b;p=c;switch(v.tag){case 1:x=v.payload;if("function"===typeof x){m=x.call(p,m,r);break a}m=x;break a;case 3:x.flags=x.flags&-65537|128;case 0:x=v.payload;r="function"===typeof x?x.call(p,m,r):x;if(null===r||void 0===r)break a;m=E({},m,r);break a;case 2:gb=!0}}null!==h.callback&&0!==h.lane&&(a.flags|=64,r=e.effects,null===r?e.effects=
[h]:r.push(h))}else p={eventTime:p,lane:r,tag:h.tag,payload:h.payload,callback:h.callback,next:null},null===l?(n=l=p,k=m):l=l.next=p,g|=r;h=h.next;if(null===h)if(h=e.shared.pending,null===h)break;else r=h,h=r.next,r.next=null,e.lastBaseUpdate=r,e.shared.pending=null}while(1);null===l&&(k=m);e.baseState=k;e.firstBaseUpdate=n;e.lastBaseUpdate=l;b=e.shared.interleaved;if(null!==b){e=b;do g|=e.lane,e=e.next;while(e!==b)}else null===f&&(e.shared.lanes=0);ra|=g;a.lanes=g;a.memoizedState=m}}function Hh(a,
b,c){a=b.effects;b.effects=null;if(null!==a)for(b=0;b<a.length;b++){var d=a[b],e=d.callback;if(null!==e){d.callback=null;d=c;if("function"!==typeof e)throw Error(m(191,e));e.call(d)}}}function ub(a){if(a===wc)throw Error(m(174));return a}function gf(a,b){y(xc,b);y(yc,a);y(Ea,wc);a=b.nodeType;switch(a){case 9:case 11:b=(b=b.documentElement)?b.namespaceURI:oe(null,"");break;default:a=8===a?b.parentNode:b,b=a.namespaceURI||null,a=a.tagName,b=oe(b,a)}v(Ea);y(Ea,b)}function Tb(a){v(Ea);v(yc);v(xc)}function Ih(a){ub(xc.current);
var b=ub(Ea.current);var c=oe(b,a.type);b!==c&&(y(yc,a),y(Ea,c))}function hf(a){yc.current===a&&(v(Ea),v(yc))}function xd(a){for(var b=a;null!==b;){if(13===b.tag){var c=b.memoizedState;if(null!==c&&(c=c.dehydrated,null===c||"$?"===c.data||"$!"===c.data))return b}else if(19===b.tag&&void 0!==b.memoizedProps.revealOrder){if(0!==(b.flags&128))return b}else if(null!==b.child){b.child.return=b;b=b.child;continue}if(b===a)break;for(;null===b.sibling;){if(null===b.return||b.return===a)return null;b=b.return}b.sibling.return=
b.return;b=b.sibling}return null}function jf(){for(var a=0;a<kf.length;a++)kf[a]._workInProgressVersionPrimary=null;kf.length=0}function V(){throw Error(m(321));}function lf(a,b){if(null===b)return!1;for(var c=0;c<b.length&&c<a.length;c++)if(!ua(a[c],b[c]))return!1;return!0}function mf(a,b,c,d,e,f){vb=f;C=b;b.memoizedState=null;b.updateQueue=null;b.lanes=0;yd.current=null===a||null===a.memoizedState?lk:mk;a=c(d,e);if(zc){f=0;do{zc=!1;Ac=0;if(25<=f)throw Error(m(301));f+=1;N=K=null;b.updateQueue=null;
yd.current=nk;a=c(d,e)}while(zc)}yd.current=zd;b=null!==K&&null!==K.next;vb=0;N=K=C=null;Ad=!1;if(b)throw Error(m(300));return a}function nf(){var a=0!==Ac;Ac=0;return a}function Fa(){var a={memoizedState:null,baseState:null,baseQueue:null,queue:null,next:null};null===N?C.memoizedState=N=a:N=N.next=a;return N}function sa(){if(null===K){var a=C.alternate;a=null!==a?a.memoizedState:null}else a=K.next;var b=null===N?C.memoizedState:N.next;if(null!==b)N=b,K=a;else{if(null===a)throw Error(m(310));K=a;
a={memoizedState:K.memoizedState,baseState:K.baseState,baseQueue:K.baseQueue,queue:K.queue,next:null};null===N?C.memoizedState=N=a:N=N.next=a}return N}function Bc(a,b){return"function"===typeof b?b(a):b}function of(a,b,c){b=sa();c=b.queue;if(null===c)throw Error(m(311));c.lastRenderedReducer=a;var d=K,e=d.baseQueue,f=c.pending;if(null!==f){if(null!==e){var g=e.next;e.next=f.next;f.next=g}d.baseQueue=e=f;c.pending=null}if(null!==e){f=e.next;d=d.baseState;var h=g=null,k=null,n=f;do{var l=n.lane;if((vb&
l)===l)null!==k&&(k=k.next={lane:0,action:n.action,hasEagerState:n.hasEagerState,eagerState:n.eagerState,next:null}),d=n.hasEagerState?n.eagerState:a(d,n.action);else{var u={lane:l,action:n.action,hasEagerState:n.hasEagerState,eagerState:n.eagerState,next:null};null===k?(h=k=u,g=d):k=k.next=u;C.lanes|=l;ra|=l}n=n.next}while(null!==n&&n!==f);null===k?g=d:k.next=h;ua(d,b.memoizedState)||(ha=!0);b.memoizedState=d;b.baseState=g;b.baseQueue=k;c.lastRenderedState=d}a=c.interleaved;if(null!==a){e=a;do f=
e.lane,C.lanes|=f,ra|=f,e=e.next;while(e!==a)}else null===e&&(c.lanes=0);return[b.memoizedState,c.dispatch]}function pf(a,b,c){b=sa();c=b.queue;if(null===c)throw Error(m(311));c.lastRenderedReducer=a;var d=c.dispatch,e=c.pending,f=b.memoizedState;if(null!==e){c.pending=null;var g=e=e.next;do f=a(f,g.action),g=g.next;while(g!==e);ua(f,b.memoizedState)||(ha=!0);b.memoizedState=f;null===b.baseQueue&&(b.baseState=f);c.lastRenderedState=f}return[f,d]}function Jh(a,b,c){}function Kh(a,b,c){c=C;var d=sa(),
e=b(),f=!ua(d.memoizedState,e);f&&(d.memoizedState=e,ha=!0);d=d.queue;qf(Lh.bind(null,c,d,a),[a]);if(d.getSnapshot!==b||f||null!==N&&N.memoizedState.tag&1){c.flags|=2048;Cc(9,Mh.bind(null,c,d,e,b),void 0,null);if(null===O)throw Error(m(349));0!==(vb&30)||Nh(c,b,e)}return e}function Nh(a,b,c){a.flags|=16384;a={getSnapshot:b,value:c};b=C.updateQueue;null===b?(b={lastEffect:null,stores:null},C.updateQueue=b,b.stores=[a]):(c=b.stores,null===c?b.stores=[a]:c.push(a))}function Mh(a,b,c,d){b.value=c;b.getSnapshot=
d;Oh(b)&&Ph(a)}function Lh(a,b,c){return c(function(){Oh(b)&&Ph(a)})}function Oh(a){var b=a.getSnapshot;a=a.value;try{var c=b();return!ua(a,c)}catch(d){return!0}}function Ph(a){var b=Oa(a,1);null!==b&&xa(b,a,1,-1)}function Qh(a){var b=Fa();"function"===typeof a&&(a=a());b.memoizedState=b.baseState=a;a={pending:null,interleaved:null,lanes:0,dispatch:null,lastRenderedReducer:Bc,lastRenderedState:a};b.queue=a;a=a.dispatch=ok.bind(null,C,a);return[b.memoizedState,a]}function Cc(a,b,c,d){a={tag:a,create:b,
destroy:c,deps:d,next:null};b=C.updateQueue;null===b?(b={lastEffect:null,stores:null},C.updateQueue=b,b.lastEffect=a.next=a):(c=b.lastEffect,null===c?b.lastEffect=a.next=a:(d=c.next,c.next=a,a.next=d,b.lastEffect=a));return a}function Rh(a){return sa().memoizedState}function Bd(a,b,c,d){var e=Fa();C.flags|=a;e.memoizedState=Cc(1|b,c,void 0,void 0===d?null:d)}function Cd(a,b,c,d){var e=sa();d=void 0===d?null:d;var f=void 0;if(null!==K){var g=K.memoizedState;f=g.destroy;if(null!==d&&lf(d,g.deps)){e.memoizedState=
Cc(b,c,f,d);return}}C.flags|=a;e.memoizedState=Cc(1|b,c,f,d)}function Sh(a,b){return Bd(8390656,8,a,b)}function qf(a,b){return Cd(2048,8,a,b)}function Th(a,b){return Cd(4,2,a,b)}function Uh(a,b){return Cd(4,4,a,b)}function Vh(a,b){if("function"===typeof b)return a=a(),b(a),function(){b(null)};if(null!==b&&void 0!==b)return a=a(),b.current=a,function(){b.current=null}}function Wh(a,b,c){c=null!==c&&void 0!==c?c.concat([a]):null;return Cd(4,4,Vh.bind(null,b,a),c)}function rf(a,b){}function Xh(a,b){var c=
sa();b=void 0===b?null:b;var d=c.memoizedState;if(null!==d&&null!==b&&lf(b,d[1]))return d[0];c.memoizedState=[a,b];return a}function Yh(a,b){var c=sa();b=void 0===b?null:b;var d=c.memoizedState;if(null!==d&&null!==b&&lf(b,d[1]))return d[0];a=a();c.memoizedState=[a,b];return a}function Zh(a,b,c){if(0===(vb&21))return a.baseState&&(a.baseState=!1,ha=!0),a.memoizedState=c;ua(c,b)||(c=Dg(),C.lanes|=c,ra|=c,a.baseState=!0);return b}function pk(a,b,c){c=z;z=0!==c&&4>c?c:4;a(!0);var d=sf.transition;sf.transition=
{};try{a(!1),b()}finally{z=c,sf.transition=d}}function $h(){return sa().memoizedState}function qk(a,b,c){var d=hb(a);c={lane:d,action:c,hasEagerState:!1,eagerState:null,next:null};if(ai(a))bi(b,c);else if(c=Eh(a,b,c,d),null!==c){var e=Z();xa(c,a,d,e);ci(c,b,d)}}function ok(a,b,c){var d=hb(a),e={lane:d,action:c,hasEagerState:!1,eagerState:null,next:null};if(ai(a))bi(b,e);else{var f=a.alternate;if(0===a.lanes&&(null===f||0===f.lanes)&&(f=b.lastRenderedReducer,null!==f))try{var g=b.lastRenderedState,
h=f(g,c);e.hasEagerState=!0;e.eagerState=h;if(ua(h,g)){var k=b.interleaved;null===k?(e.next=e,ef(b)):(e.next=k.next,k.next=e);b.interleaved=e;return}}catch(n){}finally{}c=Eh(a,b,e,d);null!==c&&(e=Z(),xa(c,a,d,e),ci(c,b,d))}}function ai(a){var b=a.alternate;return a===C||null!==b&&b===C}function bi(a,b){zc=Ad=!0;var c=a.pending;null===c?b.next=b:(b.next=c.next,c.next=b);a.pending=b}function ci(a,b,c){if(0!==(c&4194240)){var d=b.lanes;d&=a.pendingLanes;c|=d;b.lanes=c;xe(a,c)}}function ya(a,b){if(a&&
a.defaultProps){b=E({},b);a=a.defaultProps;for(var c in a)void 0===b[c]&&(b[c]=a[c]);return b}return b}function tf(a,b,c,d){b=a.memoizedState;c=c(d,b);c=null===c||void 0===c?b:E({},b,c);a.memoizedState=c;0===a.lanes&&(a.updateQueue.baseState=c)}function di(a,b,c,d,e,f,g){a=a.stateNode;return"function"===typeof a.shouldComponentUpdate?a.shouldComponentUpdate(d,f,g):b.prototype&&b.prototype.isPureReactComponent?!qc(c,d)||!qc(e,f):!0}function ei(a,b,c){var d=!1,e=cb;var f=b.contextType;"object"===typeof f&&
null!==f?f=qa(f):(e=ea(b)?pb:J.current,d=b.contextTypes,f=(d=null!==d&&void 0!==d)?Nb(a,e):cb);b=new b(c,f);a.memoizedState=null!==b.state&&void 0!==b.state?b.state:null;b.updater=Dd;a.stateNode=b;b._reactInternals=a;d&&(a=a.stateNode,a.__reactInternalMemoizedUnmaskedChildContext=e,a.__reactInternalMemoizedMaskedChildContext=f);return b}function fi(a,b,c,d){a=b.state;"function"===typeof b.componentWillReceiveProps&&b.componentWillReceiveProps(c,d);"function"===typeof b.UNSAFE_componentWillReceiveProps&&
b.UNSAFE_componentWillReceiveProps(c,d);b.state!==a&&Dd.enqueueReplaceState(b,b.state,null)}function uf(a,b,c,d){var e=a.stateNode;e.props=c;e.state=a.memoizedState;e.refs={};ff(a);var f=b.contextType;"object"===typeof f&&null!==f?e.context=qa(f):(f=ea(b)?pb:J.current,e.context=Nb(a,f));e.state=a.memoizedState;f=b.getDerivedStateFromProps;"function"===typeof f&&(tf(a,b,f,c),e.state=a.memoizedState);"function"===typeof b.getDerivedStateFromProps||"function"===typeof e.getSnapshotBeforeUpdate||"function"!==
typeof e.UNSAFE_componentWillMount&&"function"!==typeof e.componentWillMount||(b=e.state,"function"===typeof e.componentWillMount&&e.componentWillMount(),"function"===typeof e.UNSAFE_componentWillMount&&e.UNSAFE_componentWillMount(),b!==e.state&&Dd.enqueueReplaceState(e,e.state,null),wd(a,c,e,d),e.state=a.memoizedState);"function"===typeof e.componentDidMount&&(a.flags|=4194308)}function Ub(a,b){try{var c="",d=b;do c+=fj(d),d=d.return;while(d);var e=c}catch(f){e="\nError generating stack: "+f.message+
"\n"+f.stack}return{value:a,source:b,stack:e,digest:null}}function vf(a,b,c){return{value:a,source:null,stack:null!=c?c:null,digest:null!=b?b:null}}function wf(a,b){try{console.error(b.value)}catch(c){setTimeout(function(){throw c;})}}function gi(a,b,c){c=Pa(-1,c);c.tag=3;c.payload={element:null};var d=b.value;c.callback=function(){Ed||(Ed=!0,xf=d);wf(a,b)};return c}function hi(a,b,c){c=Pa(-1,c);c.tag=3;var d=a.type.getDerivedStateFromError;if("function"===typeof d){var e=b.value;c.payload=function(){return d(e)};
c.callback=function(){wf(a,b)}}var f=a.stateNode;null!==f&&"function"===typeof f.componentDidCatch&&(c.callback=function(){wf(a,b);"function"!==typeof d&&(null===ib?ib=new Set([this]):ib.add(this));var c=b.stack;this.componentDidCatch(b.value,{componentStack:null!==c?c:""})});return c}function ii(a,b,c){var d=a.pingCache;if(null===d){d=a.pingCache=new rk;var e=new Set;d.set(b,e)}else e=d.get(b),void 0===e&&(e=new Set,d.set(b,e));e.has(c)||(e.add(c),a=sk.bind(null,a,b,c),b.then(a,a))}function ji(a){do{var b;
if(b=13===a.tag)b=a.memoizedState,b=null!==b?null!==b.dehydrated?!0:!1:!0;if(b)return a;a=a.return}while(null!==a);return null}function ki(a,b,c,d,e){if(0===(a.mode&1))return a===b?a.flags|=65536:(a.flags|=128,c.flags|=131072,c.flags&=-52805,1===c.tag&&(null===c.alternate?c.tag=17:(b=Pa(-1,1),b.tag=2,fb(c,b,1))),c.lanes|=1),a;a.flags|=65536;a.lanes=e;return a}function aa(a,b,c,d){b.child=null===a?li(b,null,c,d):Vb(b,a.child,c,d)}function mi(a,b,c,d,e){c=c.render;var f=b.ref;Sb(b,e);d=mf(a,b,c,d,f,
e);c=nf();if(null!==a&&!ha)return b.updateQueue=a.updateQueue,b.flags&=-2053,a.lanes&=~e,Qa(a,b,e);D&&c&&Ue(b);b.flags|=1;aa(a,b,d,e);return b.child}function ni(a,b,c,d,e){if(null===a){var f=c.type;if("function"===typeof f&&!yf(f)&&void 0===f.defaultProps&&null===c.compare&&void 0===c.defaultProps)return b.tag=15,b.type=f,oi(a,b,f,d,e);a=rd(c.type,null,d,b,b.mode,e);a.ref=b.ref;a.return=b;return b.child=a}f=a.child;if(0===(a.lanes&e)){var g=f.memoizedProps;c=c.compare;c=null!==c?c:qc;if(c(g,d)&&a.ref===
b.ref)return Qa(a,b,e)}b.flags|=1;a=eb(f,d);a.ref=b.ref;a.return=b;return b.child=a}function oi(a,b,c,d,e){if(null!==a){var f=a.memoizedProps;if(qc(f,d)&&a.ref===b.ref)if(ha=!1,b.pendingProps=d=f,0!==(a.lanes&e))0!==(a.flags&131072)&&(ha=!0);else return b.lanes=a.lanes,Qa(a,b,e)}return zf(a,b,c,d,e)}function pi(a,b,c){var d=b.pendingProps,e=d.children,f=null!==a?a.memoizedState:null;if("hidden"===d.mode)if(0===(b.mode&1))b.memoizedState={baseLanes:0,cachePool:null,transitions:null},y(Ga,ba),ba|=c;
else{if(0===(c&1073741824))return a=null!==f?f.baseLanes|c:c,b.lanes=b.childLanes=1073741824,b.memoizedState={baseLanes:a,cachePool:null,transitions:null},b.updateQueue=null,y(Ga,ba),ba|=a,null;b.memoizedState={baseLanes:0,cachePool:null,transitions:null};d=null!==f?f.baseLanes:c;y(Ga,ba);ba|=d}else null!==f?(d=f.baseLanes|c,b.memoizedState=null):d=c,y(Ga,ba),ba|=d;aa(a,b,e,c);return b.child}function qi(a,b){var c=b.ref;if(null===a&&null!==c||null!==a&&a.ref!==c)b.flags|=512,b.flags|=2097152}function zf(a,
b,c,d,e){var f=ea(c)?pb:J.current;f=Nb(b,f);Sb(b,e);c=mf(a,b,c,d,f,e);d=nf();if(null!==a&&!ha)return b.updateQueue=a.updateQueue,b.flags&=-2053,a.lanes&=~e,Qa(a,b,e);D&&d&&Ue(b);b.flags|=1;aa(a,b,c,e);return b.child}function ri(a,b,c,d,e){if(ea(c)){var f=!0;ld(b)}else f=!1;Sb(b,e);if(null===b.stateNode)Fd(a,b),ei(b,c,d),uf(b,c,d,e),d=!0;else if(null===a){var g=b.stateNode,h=b.memoizedProps;g.props=h;var k=g.context,n=c.contextType;"object"===typeof n&&null!==n?n=qa(n):(n=ea(c)?pb:J.current,n=Nb(b,
n));var l=c.getDerivedStateFromProps,m="function"===typeof l||"function"===typeof g.getSnapshotBeforeUpdate;m||"function"!==typeof g.UNSAFE_componentWillReceiveProps&&"function"!==typeof g.componentWillReceiveProps||(h!==d||k!==n)&&fi(b,g,d,n);gb=!1;var r=b.memoizedState;g.state=r;wd(b,d,g,e);k=b.memoizedState;h!==d||r!==k||S.current||gb?("function"===typeof l&&(tf(b,c,l,d),k=b.memoizedState),(h=gb||di(b,c,h,d,r,k,n))?(m||"function"!==typeof g.UNSAFE_componentWillMount&&"function"!==typeof g.componentWillMount||
("function"===typeof g.componentWillMount&&g.componentWillMount(),"function"===typeof g.UNSAFE_componentWillMount&&g.UNSAFE_componentWillMount()),"function"===typeof g.componentDidMount&&(b.flags|=4194308)):("function"===typeof g.componentDidMount&&(b.flags|=4194308),b.memoizedProps=d,b.memoizedState=k),g.props=d,g.state=k,g.context=n,d=h):("function"===typeof g.componentDidMount&&(b.flags|=4194308),d=!1)}else{g=b.stateNode;Fh(a,b);h=b.memoizedProps;n=b.type===b.elementType?h:ya(b.type,h);g.props=
n;m=b.pendingProps;r=g.context;k=c.contextType;"object"===typeof k&&null!==k?k=qa(k):(k=ea(c)?pb:J.current,k=Nb(b,k));var p=c.getDerivedStateFromProps;(l="function"===typeof p||"function"===typeof g.getSnapshotBeforeUpdate)||"function"!==typeof g.UNSAFE_componentWillReceiveProps&&"function"!==typeof g.componentWillReceiveProps||(h!==m||r!==k)&&fi(b,g,d,k);gb=!1;r=b.memoizedState;g.state=r;wd(b,d,g,e);var x=b.memoizedState;h!==m||r!==x||S.current||gb?("function"===typeof p&&(tf(b,c,p,d),x=b.memoizedState),
(n=gb||di(b,c,n,d,r,x,k)||!1)?(l||"function"!==typeof g.UNSAFE_componentWillUpdate&&"function"!==typeof g.componentWillUpdate||("function"===typeof g.componentWillUpdate&&g.componentWillUpdate(d,x,k),"function"===typeof g.UNSAFE_componentWillUpdate&&g.UNSAFE_componentWillUpdate(d,x,k)),"function"===typeof g.componentDidUpdate&&(b.flags|=4),"function"===typeof g.getSnapshotBeforeUpdate&&(b.flags|=1024)):("function"!==typeof g.componentDidUpdate||h===a.memoizedProps&&r===a.memoizedState||(b.flags|=
4),"function"!==typeof g.getSnapshotBeforeUpdate||h===a.memoizedProps&&r===a.memoizedState||(b.flags|=1024),b.memoizedProps=d,b.memoizedState=x),g.props=d,g.state=x,g.context=k,d=n):("function"!==typeof g.componentDidUpdate||h===a.memoizedProps&&r===a.memoizedState||(b.flags|=4),"function"!==typeof g.getSnapshotBeforeUpdate||h===a.memoizedProps&&r===a.memoizedState||(b.flags|=1024),d=!1)}return Af(a,b,c,d,f,e)}function Af(a,b,c,d,e,f){qi(a,b);var g=0!==(b.flags&128);if(!d&&!g)return e&&vh(b,c,!1),
Qa(a,b,f);d=b.stateNode;tk.current=b;var h=g&&"function"!==typeof c.getDerivedStateFromError?null:d.render();b.flags|=1;null!==a&&g?(b.child=Vb(b,a.child,null,f),b.child=Vb(b,null,h,f)):aa(a,b,h,f);b.memoizedState=d.state;e&&vh(b,c,!0);return b.child}function si(a){var b=a.stateNode;b.pendingContext?th(a,b.pendingContext,b.pendingContext!==b.context):b.context&&th(a,b.context,!1);gf(a,b.containerInfo)}function ti(a,b,c,d,e){Qb();Ye(e);b.flags|=256;aa(a,b,c,d);return b.child}function Bf(a){return{baseLanes:a,
cachePool:null,transitions:null}}function ui(a,b,c){var d=b.pendingProps,e=F.current,f=!1,g=0!==(b.flags&128),h;(h=g)||(h=null!==a&&null===a.memoizedState?!1:0!==(e&2));if(h)f=!0,b.flags&=-129;else if(null===a||null!==a.memoizedState)e|=1;y(F,e&1);if(null===a){Xe(b);a=b.memoizedState;if(null!==a&&(a=a.dehydrated,null!==a))return 0===(b.mode&1)?b.lanes=1:"$!"===a.data?b.lanes=8:b.lanes=1073741824,null;g=d.children;a=d.fallback;return f?(d=b.mode,f=b.child,g={mode:"hidden",children:g},0===(d&1)&&null!==
f?(f.childLanes=0,f.pendingProps=g):f=Gd(g,d,0,null),a=sb(a,d,c,null),f.return=b,a.return=b,f.sibling=a,b.child=f,b.child.memoizedState=Bf(c),b.memoizedState=Cf,a):Df(b,g)}e=a.memoizedState;if(null!==e&&(h=e.dehydrated,null!==h))return uk(a,b,g,d,h,e,c);if(f){f=d.fallback;g=b.mode;e=a.child;h=e.sibling;var k={mode:"hidden",children:d.children};0===(g&1)&&b.child!==e?(d=b.child,d.childLanes=0,d.pendingProps=k,b.deletions=null):(d=eb(e,k),d.subtreeFlags=e.subtreeFlags&14680064);null!==h?f=eb(h,f):(f=
sb(f,g,c,null),f.flags|=2);f.return=b;d.return=b;d.sibling=f;b.child=d;d=f;f=b.child;g=a.child.memoizedState;g=null===g?Bf(c):{baseLanes:g.baseLanes|c,cachePool:null,transitions:g.transitions};f.memoizedState=g;f.childLanes=a.childLanes&~c;b.memoizedState=Cf;return d}f=a.child;a=f.sibling;d=eb(f,{mode:"visible",children:d.children});0===(b.mode&1)&&(d.lanes=c);d.return=b;d.sibling=null;null!==a&&(c=b.deletions,null===c?(b.deletions=[a],b.flags|=16):c.push(a));b.child=d;b.memoizedState=null;return d}
function Df(a,b,c){b=Gd({mode:"visible",children:b},a.mode,0,null);b.return=a;return a.child=b}function Hd(a,b,c,d){null!==d&&Ye(d);Vb(b,a.child,null,c);a=Df(b,b.pendingProps.children);a.flags|=2;b.memoizedState=null;return a}function uk(a,b,c,d,e,f,g){if(c){if(b.flags&256)return b.flags&=-257,d=vf(Error(m(422))),Hd(a,b,g,d);if(null!==b.memoizedState)return b.child=a.child,b.flags|=128,null;f=d.fallback;e=b.mode;d=Gd({mode:"visible",children:d.children},e,0,null);f=sb(f,e,g,null);f.flags|=2;d.return=
b;f.return=b;d.sibling=f;b.child=d;0!==(b.mode&1)&&Vb(b,a.child,null,g);b.child.memoizedState=Bf(g);b.memoizedState=Cf;return f}if(0===(b.mode&1))return Hd(a,b,g,null);if("$!"===e.data){d=e.nextSibling&&e.nextSibling.dataset;if(d)var h=d.dgst;d=h;f=Error(m(419));d=vf(f,d,void 0);return Hd(a,b,g,d)}h=0!==(g&a.childLanes);if(ha||h){d=O;if(null!==d){switch(g&-g){case 4:e=2;break;case 16:e=8;break;case 64:case 128:case 256:case 512:case 1024:case 2048:case 4096:case 8192:case 16384:case 32768:case 65536:case 131072:case 262144:case 524288:case 1048576:case 2097152:case 4194304:case 8388608:case 16777216:case 33554432:case 67108864:e=
32;break;case 536870912:e=268435456;break;default:e=0}e=0!==(e&(d.suspendedLanes|g))?0:e;0!==e&&e!==f.retryLane&&(f.retryLane=e,Oa(a,e),xa(d,a,e,-1))}Ef();d=vf(Error(m(421)));return Hd(a,b,g,d)}if("$?"===e.data)return b.flags|=128,b.child=a.child,b=vk.bind(null,a),e._reactRetry=b,null;a=f.treeContext;fa=Ka(e.nextSibling);la=b;D=!0;wa=null;null!==a&&(na[oa++]=Ma,na[oa++]=Na,na[oa++]=rb,Ma=a.id,Na=a.overflow,rb=b);b=Df(b,d.children);b.flags|=4096;return b}function vi(a,b,c){a.lanes|=b;var d=a.alternate;
null!==d&&(d.lanes|=b);df(a.return,b,c)}function Ff(a,b,c,d,e){var f=a.memoizedState;null===f?a.memoizedState={isBackwards:b,rendering:null,renderingStartTime:0,last:d,tail:c,tailMode:e}:(f.isBackwards=b,f.rendering=null,f.renderingStartTime=0,f.last=d,f.tail=c,f.tailMode=e)}function wi(a,b,c){var d=b.pendingProps,e=d.revealOrder,f=d.tail;aa(a,b,d.children,c);d=F.current;if(0!==(d&2))d=d&1|2,b.flags|=128;else{if(null!==a&&0!==(a.flags&128))a:for(a=b.child;null!==a;){if(13===a.tag)null!==a.memoizedState&&
vi(a,c,b);else if(19===a.tag)vi(a,c,b);else if(null!==a.child){a.child.return=a;a=a.child;continue}if(a===b)break a;for(;null===a.sibling;){if(null===a.return||a.return===b)break a;a=a.return}a.sibling.return=a.return;a=a.sibling}d&=1}y(F,d);if(0===(b.mode&1))b.memoizedState=null;else switch(e){case "forwards":c=b.child;for(e=null;null!==c;)a=c.alternate,null!==a&&null===xd(a)&&(e=c),c=c.sibling;c=e;null===c?(e=b.child,b.child=null):(e=c.sibling,c.sibling=null);Ff(b,!1,e,c,f);break;case "backwards":c=
null;e=b.child;for(b.child=null;null!==e;){a=e.alternate;if(null!==a&&null===xd(a)){b.child=e;break}a=e.sibling;e.sibling=c;c=e;e=a}Ff(b,!0,c,null,f);break;case "together":Ff(b,!1,null,null,void 0);break;default:b.memoizedState=null}return b.child}function Fd(a,b){0===(b.mode&1)&&null!==a&&(a.alternate=null,b.alternate=null,b.flags|=2)}function Qa(a,b,c){null!==a&&(b.dependencies=a.dependencies);ra|=b.lanes;if(0===(c&b.childLanes))return null;if(null!==a&&b.child!==a.child)throw Error(m(153));if(null!==
b.child){a=b.child;c=eb(a,a.pendingProps);b.child=c;for(c.return=b;null!==a.sibling;)a=a.sibling,c=c.sibling=eb(a,a.pendingProps),c.return=b;c.sibling=null}return b.child}function wk(a,b,c){switch(b.tag){case 3:si(b);Qb();break;case 5:Ih(b);break;case 1:ea(b.type)&&ld(b);break;case 4:gf(b,b.stateNode.containerInfo);break;case 10:var d=b.type._context,e=b.memoizedProps.value;y(ud,d._currentValue);d._currentValue=e;break;case 13:d=b.memoizedState;if(null!==d){if(null!==d.dehydrated)return y(F,F.current&
1),b.flags|=128,null;if(0!==(c&b.child.childLanes))return ui(a,b,c);y(F,F.current&1);a=Qa(a,b,c);return null!==a?a.sibling:null}y(F,F.current&1);break;case 19:d=0!==(c&b.childLanes);if(0!==(a.flags&128)){if(d)return wi(a,b,c);b.flags|=128}e=b.memoizedState;null!==e&&(e.rendering=null,e.tail=null,e.lastEffect=null);y(F,F.current);if(d)break;else return null;case 22:case 23:return b.lanes=0,pi(a,b,c)}return Qa(a,b,c)}function Dc(a,b){if(!D)switch(a.tailMode){case "hidden":b=a.tail;for(var c=null;null!==
b;)null!==b.alternate&&(c=b),b=b.sibling;null===c?a.tail=null:c.sibling=null;break;case "collapsed":c=a.tail;for(var d=null;null!==c;)null!==c.alternate&&(d=c),c=c.sibling;null===d?b||null===a.tail?a.tail=null:a.tail.sibling=null:d.sibling=null}}function W(a){var b=null!==a.alternate&&a.alternate.child===a.child,c=0,d=0;if(b)for(var e=a.child;null!==e;)c|=e.lanes|e.childLanes,d|=e.subtreeFlags&14680064,d|=e.flags&14680064,e.return=a,e=e.sibling;else for(e=a.child;null!==e;)c|=e.lanes|e.childLanes,
d|=e.subtreeFlags,d|=e.flags,e.return=a,e=e.sibling;a.subtreeFlags|=d;a.childLanes=c;return b}function xk(a,b,c){var d=b.pendingProps;Ve(b);switch(b.tag){case 2:case 16:case 15:case 0:case 11:case 7:case 8:case 12:case 9:case 14:return W(b),null;case 1:return ea(b.type)&&(v(S),v(J)),W(b),null;case 3:d=b.stateNode;Tb();v(S);v(J);jf();d.pendingContext&&(d.context=d.pendingContext,d.pendingContext=null);if(null===a||null===a.child)pd(b)?b.flags|=4:null===a||a.memoizedState.isDehydrated&&0===(b.flags&
256)||(b.flags|=1024,null!==wa&&(Gf(wa),wa=null));xi(a,b);W(b);return null;case 5:hf(b);var e=ub(xc.current);c=b.type;if(null!==a&&null!=b.stateNode)yk(a,b,c,d,e),a.ref!==b.ref&&(b.flags|=512,b.flags|=2097152);else{if(!d){if(null===b.stateNode)throw Error(m(166));W(b);return null}a=ub(Ea.current);if(pd(b)){d=b.stateNode;c=b.type;var f=b.memoizedProps;d[Da]=b;d[uc]=f;a=0!==(b.mode&1);switch(c){case "dialog":B("cancel",d);B("close",d);break;case "iframe":case "object":case "embed":B("load",d);break;
case "video":case "audio":for(e=0;e<Ec.length;e++)B(Ec[e],d);break;case "source":B("error",d);break;case "img":case "image":case "link":B("error",d);B("load",d);break;case "details":B("toggle",d);break;case "input":kg(d,f);B("invalid",d);break;case "select":d._wrapperState={wasMultiple:!!f.multiple};B("invalid",d);break;case "textarea":ng(d,f),B("invalid",d)}pe(c,f);e=null;for(var g in f)if(f.hasOwnProperty(g)){var h=f[g];"children"===g?"string"===typeof h?d.textContent!==h&&(!0!==f.suppressHydrationWarning&&
jd(d.textContent,h,a),e=["children",h]):"number"===typeof h&&d.textContent!==""+h&&(!0!==f.suppressHydrationWarning&&jd(d.textContent,h,a),e=["children",""+h]):$b.hasOwnProperty(g)&&null!=h&&"onScroll"===g&&B("scroll",d)}switch(c){case "input":Pc(d);mg(d,f,!0);break;case "textarea":Pc(d);pg(d);break;case "select":case "option":break;default:"function"===typeof f.onClick&&(d.onclick=kd)}d=e;b.updateQueue=d;null!==d&&(b.flags|=4)}else{g=9===e.nodeType?e:e.ownerDocument;"http://www.w3.org/1999/xhtml"===
a&&(a=qg(c));"http://www.w3.org/1999/xhtml"===a?"script"===c?(a=g.createElement("div"),a.innerHTML="<script>\x3c/script>",a=a.removeChild(a.firstChild)):"string"===typeof d.is?a=g.createElement(c,{is:d.is}):(a=g.createElement(c),"select"===c&&(g=a,d.multiple?g.multiple=!0:d.size&&(g.size=d.size))):a=g.createElementNS(a,c);a[Da]=b;a[uc]=d;zk(a,b,!1,!1);b.stateNode=a;a:{g=qe(c,d);switch(c){case "dialog":B("cancel",a);B("close",a);e=d;break;case "iframe":case "object":case "embed":B("load",a);e=d;break;
case "video":case "audio":for(e=0;e<Ec.length;e++)B(Ec[e],a);e=d;break;case "source":B("error",a);e=d;break;case "img":case "image":case "link":B("error",a);B("load",a);e=d;break;case "details":B("toggle",a);e=d;break;case "input":kg(a,d);e=ke(a,d);B("invalid",a);break;case "option":e=d;break;case "select":a._wrapperState={wasMultiple:!!d.multiple};e=E({},d,{value:void 0});B("invalid",a);break;case "textarea":ng(a,d);e=ne(a,d);B("invalid",a);break;default:e=d}pe(c,e);h=e;for(f in h)if(h.hasOwnProperty(f)){var k=
h[f];"style"===f?sg(a,k):"dangerouslySetInnerHTML"===f?(k=k?k.__html:void 0,null!=k&&yi(a,k)):"children"===f?"string"===typeof k?("textarea"!==c||""!==k)&&Fc(a,k):"number"===typeof k&&Fc(a,""+k):"suppressContentEditableWarning"!==f&&"suppressHydrationWarning"!==f&&"autoFocus"!==f&&($b.hasOwnProperty(f)?null!=k&&"onScroll"===f&&B("scroll",a):null!=k&&$d(a,f,k,g))}switch(c){case "input":Pc(a);mg(a,d,!1);break;case "textarea":Pc(a);pg(a);break;case "option":null!=d.value&&a.setAttribute("value",""+Ua(d.value));
break;case "select":a.multiple=!!d.multiple;f=d.value;null!=f?Db(a,!!d.multiple,f,!1):null!=d.defaultValue&&Db(a,!!d.multiple,d.defaultValue,!0);break;default:"function"===typeof e.onClick&&(a.onclick=kd)}switch(c){case "button":case "input":case "select":case "textarea":d=!!d.autoFocus;break a;case "img":d=!0;break a;default:d=!1}}d&&(b.flags|=4)}null!==b.ref&&(b.flags|=512,b.flags|=2097152)}W(b);return null;case 6:if(a&&null!=b.stateNode)Ak(a,b,a.memoizedProps,d);else{if("string"!==typeof d&&null===
b.stateNode)throw Error(m(166));c=ub(xc.current);ub(Ea.current);if(pd(b)){d=b.stateNode;c=b.memoizedProps;d[Da]=b;if(f=d.nodeValue!==c)if(a=la,null!==a)switch(a.tag){case 3:jd(d.nodeValue,c,0!==(a.mode&1));break;case 5:!0!==a.memoizedProps.suppressHydrationWarning&&jd(d.nodeValue,c,0!==(a.mode&1))}f&&(b.flags|=4)}else d=(9===c.nodeType?c:c.ownerDocument).createTextNode(d),d[Da]=b,b.stateNode=d}W(b);return null;case 13:v(F);d=b.memoizedState;if(null===a||null!==a.memoizedState&&null!==a.memoizedState.dehydrated){if(D&&
null!==fa&&0!==(b.mode&1)&&0===(b.flags&128)){for(f=fa;f;)f=Ka(f.nextSibling);Qb();b.flags|=98560;f=!1}else if(f=pd(b),null!==d&&null!==d.dehydrated){if(null===a){if(!f)throw Error(m(318));f=b.memoizedState;f=null!==f?f.dehydrated:null;if(!f)throw Error(m(317));f[Da]=b}else Qb(),0===(b.flags&128)&&(b.memoizedState=null),b.flags|=4;W(b);f=!1}else null!==wa&&(Gf(wa),wa=null),f=!0;if(!f)return b.flags&65536?b:null}if(0!==(b.flags&128))return b.lanes=c,b;d=null!==d;d!==(null!==a&&null!==a.memoizedState)&&
d&&(b.child.flags|=8192,0!==(b.mode&1)&&(null===a||0!==(F.current&1)?0===L&&(L=3):Ef()));null!==b.updateQueue&&(b.flags|=4);W(b);return null;case 4:return Tb(),xi(a,b),null===a&&sc(b.stateNode.containerInfo),W(b),null;case 10:return cf(b.type._context),W(b),null;case 17:return ea(b.type)&&(v(S),v(J)),W(b),null;case 19:v(F);f=b.memoizedState;if(null===f)return W(b),null;d=0!==(b.flags&128);g=f.rendering;if(null===g)if(d)Dc(f,!1);else{if(0!==L||null!==a&&0!==(a.flags&128))for(a=b.child;null!==a;){g=
xd(a);if(null!==g){b.flags|=128;Dc(f,!1);d=g.updateQueue;null!==d&&(b.updateQueue=d,b.flags|=4);b.subtreeFlags=0;d=c;for(c=b.child;null!==c;)f=c,a=d,f.flags&=14680066,g=f.alternate,null===g?(f.childLanes=0,f.lanes=a,f.child=null,f.subtreeFlags=0,f.memoizedProps=null,f.memoizedState=null,f.updateQueue=null,f.dependencies=null,f.stateNode=null):(f.childLanes=g.childLanes,f.lanes=g.lanes,f.child=g.child,f.subtreeFlags=0,f.deletions=null,f.memoizedProps=g.memoizedProps,f.memoizedState=g.memoizedState,
f.updateQueue=g.updateQueue,f.type=g.type,a=g.dependencies,f.dependencies=null===a?null:{lanes:a.lanes,firstContext:a.firstContext}),c=c.sibling;y(F,F.current&1|2);return b.child}a=a.sibling}null!==f.tail&&P()>Hf&&(b.flags|=128,d=!0,Dc(f,!1),b.lanes=4194304)}else{if(!d)if(a=xd(g),null!==a){if(b.flags|=128,d=!0,c=a.updateQueue,null!==c&&(b.updateQueue=c,b.flags|=4),Dc(f,!0),null===f.tail&&"hidden"===f.tailMode&&!g.alternate&&!D)return W(b),null}else 2*P()-f.renderingStartTime>Hf&&1073741824!==c&&(b.flags|=
128,d=!0,Dc(f,!1),b.lanes=4194304);f.isBackwards?(g.sibling=b.child,b.child=g):(c=f.last,null!==c?c.sibling=g:b.child=g,f.last=g)}if(null!==f.tail)return b=f.tail,f.rendering=b,f.tail=b.sibling,f.renderingStartTime=P(),b.sibling=null,c=F.current,y(F,d?c&1|2:c&1),b;W(b);return null;case 22:case 23:return ba=Ga.current,v(Ga),d=null!==b.memoizedState,null!==a&&null!==a.memoizedState!==d&&(b.flags|=8192),d&&0!==(b.mode&1)?0!==(ba&1073741824)&&(W(b),b.subtreeFlags&6&&(b.flags|=8192)):W(b),null;case 24:return null;
case 25:return null}throw Error(m(156,b.tag));}function Bk(a,b,c){Ve(b);switch(b.tag){case 1:return ea(b.type)&&(v(S),v(J)),a=b.flags,a&65536?(b.flags=a&-65537|128,b):null;case 3:return Tb(),v(S),v(J),jf(),a=b.flags,0!==(a&65536)&&0===(a&128)?(b.flags=a&-65537|128,b):null;case 5:return hf(b),null;case 13:v(F);a=b.memoizedState;if(null!==a&&null!==a.dehydrated){if(null===b.alternate)throw Error(m(340));Qb()}a=b.flags;return a&65536?(b.flags=a&-65537|128,b):null;case 19:return v(F),null;case 4:return Tb(),
null;case 10:return cf(b.type._context),null;case 22:case 23:return ba=Ga.current,v(Ga),null;case 24:return null;default:return null}}function Wb(a,b){var c=a.ref;if(null!==c)if("function"===typeof c)try{c(null)}catch(d){G(a,b,d)}else c.current=null}function If(a,b,c){try{c()}catch(d){G(a,b,d)}}function Ck(a,b){Jf=Zc;a=ch();if(Ie(a)){if("selectionStart"in a)var c={start:a.selectionStart,end:a.selectionEnd};else a:{c=(c=a.ownerDocument)&&c.defaultView||window;var d=c.getSelection&&c.getSelection();
if(d&&0!==d.rangeCount){c=d.anchorNode;var e=d.anchorOffset,f=d.focusNode;d=d.focusOffset;try{c.nodeType,f.nodeType}catch(M){c=null;break a}var g=0,h=-1,k=-1,n=0,q=0,u=a,r=null;b:for(;;){for(var p;;){u!==c||0!==e&&3!==u.nodeType||(h=g+e);u!==f||0!==d&&3!==u.nodeType||(k=g+d);3===u.nodeType&&(g+=u.nodeValue.length);if(null===(p=u.firstChild))break;r=u;u=p}for(;;){if(u===a)break b;r===c&&++n===e&&(h=g);r===f&&++q===d&&(k=g);if(null!==(p=u.nextSibling))break;u=r;r=u.parentNode}u=p}c=-1===h||-1===k?null:
{start:h,end:k}}else c=null}c=c||{start:0,end:0}}else c=null;Kf={focusedElem:a,selectionRange:c};Zc=!1;for(l=b;null!==l;)if(b=l,a=b.child,0!==(b.subtreeFlags&1028)&&null!==a)a.return=b,l=a;else for(;null!==l;){b=l;try{var x=b.alternate;if(0!==(b.flags&1024))switch(b.tag){case 0:case 11:case 15:break;case 1:if(null!==x){var v=x.memoizedProps,z=x.memoizedState,w=b.stateNode,A=w.getSnapshotBeforeUpdate(b.elementType===b.type?v:ya(b.type,v),z);w.__reactInternalSnapshotBeforeUpdate=A}break;case 3:var t=
b.stateNode.containerInfo;1===t.nodeType?t.textContent="":9===t.nodeType&&t.documentElement&&t.removeChild(t.documentElement);break;case 5:case 6:case 4:case 17:break;default:throw Error(m(163));}}catch(M){G(b,b.return,M)}a=b.sibling;if(null!==a){a.return=b.return;l=a;break}l=b.return}x=zi;zi=!1;return x}function Gc(a,b,c){var d=b.updateQueue;d=null!==d?d.lastEffect:null;if(null!==d){var e=d=d.next;do{if((e.tag&a)===a){var f=e.destroy;e.destroy=void 0;void 0!==f&&If(b,c,f)}e=e.next}while(e!==d)}}
function Id(a,b){b=b.updateQueue;b=null!==b?b.lastEffect:null;if(null!==b){var c=b=b.next;do{if((c.tag&a)===a){var d=c.create;c.destroy=d()}c=c.next}while(c!==b)}}function Lf(a){var b=a.ref;if(null!==b){var c=a.stateNode;switch(a.tag){case 5:a=c;break;default:a=c}"function"===typeof b?b(a):b.current=a}}function Ai(a){var b=a.alternate;null!==b&&(a.alternate=null,Ai(b));a.child=null;a.deletions=null;a.sibling=null;5===a.tag&&(b=a.stateNode,null!==b&&(delete b[Da],delete b[uc],delete b[Me],delete b[Dk],
delete b[Ek]));a.stateNode=null;a.return=null;a.dependencies=null;a.memoizedProps=null;a.memoizedState=null;a.pendingProps=null;a.stateNode=null;a.updateQueue=null}function Bi(a){return 5===a.tag||3===a.tag||4===a.tag}function Ci(a){a:for(;;){for(;null===a.sibling;){if(null===a.return||Bi(a.return))return null;a=a.return}a.sibling.return=a.return;for(a=a.sibling;5!==a.tag&&6!==a.tag&&18!==a.tag;){if(a.flags&2)continue a;if(null===a.child||4===a.tag)continue a;else a.child.return=a,a=a.child}if(!(a.flags&
2))return a.stateNode}}function Mf(a,b,c){var d=a.tag;if(5===d||6===d)a=a.stateNode,b?8===c.nodeType?c.parentNode.insertBefore(a,b):c.insertBefore(a,b):(8===c.nodeType?(b=c.parentNode,b.insertBefore(a,c)):(b=c,b.appendChild(a)),c=c._reactRootContainer,null!==c&&void 0!==c||null!==b.onclick||(b.onclick=kd));else if(4!==d&&(a=a.child,null!==a))for(Mf(a,b,c),a=a.sibling;null!==a;)Mf(a,b,c),a=a.sibling}function Nf(a,b,c){var d=a.tag;if(5===d||6===d)a=a.stateNode,b?c.insertBefore(a,b):c.appendChild(a);
else if(4!==d&&(a=a.child,null!==a))for(Nf(a,b,c),a=a.sibling;null!==a;)Nf(a,b,c),a=a.sibling}function jb(a,b,c){for(c=c.child;null!==c;)Di(a,b,c),c=c.sibling}function Di(a,b,c){if(Ca&&"function"===typeof Ca.onCommitFiberUnmount)try{Ca.onCommitFiberUnmount(Uc,c)}catch(h){}switch(c.tag){case 5:X||Wb(c,b);case 6:var d=T,e=za;T=null;jb(a,b,c);T=d;za=e;null!==T&&(za?(a=T,c=c.stateNode,8===a.nodeType?a.parentNode.removeChild(c):a.removeChild(c)):T.removeChild(c.stateNode));break;case 18:null!==T&&(za?
(a=T,c=c.stateNode,8===a.nodeType?Re(a.parentNode,c):1===a.nodeType&&Re(a,c),nc(a)):Re(T,c.stateNode));break;case 4:d=T;e=za;T=c.stateNode.containerInfo;za=!0;jb(a,b,c);T=d;za=e;break;case 0:case 11:case 14:case 15:if(!X&&(d=c.updateQueue,null!==d&&(d=d.lastEffect,null!==d))){e=d=d.next;do{var f=e,g=f.destroy;f=f.tag;void 0!==g&&(0!==(f&2)?If(c,b,g):0!==(f&4)&&If(c,b,g));e=e.next}while(e!==d)}jb(a,b,c);break;case 1:if(!X&&(Wb(c,b),d=c.stateNode,"function"===typeof d.componentWillUnmount))try{d.props=
c.memoizedProps,d.state=c.memoizedState,d.componentWillUnmount()}catch(h){G(c,b,h)}jb(a,b,c);break;case 21:jb(a,b,c);break;case 22:c.mode&1?(X=(d=X)||null!==c.memoizedState,jb(a,b,c),X=d):jb(a,b,c);break;default:jb(a,b,c)}}function Ei(a){var b=a.updateQueue;if(null!==b){a.updateQueue=null;var c=a.stateNode;null===c&&(c=a.stateNode=new Fk);b.forEach(function(b){var d=Gk.bind(null,a,b);c.has(b)||(c.add(b),b.then(d,d))})}}function Aa(a,b,c){c=b.deletions;if(null!==c)for(var d=0;d<c.length;d++){var e=
c[d];try{var f=a,g=b,h=g;a:for(;null!==h;){switch(h.tag){case 5:T=h.stateNode;za=!1;break a;case 3:T=h.stateNode.containerInfo;za=!0;break a;case 4:T=h.stateNode.containerInfo;za=!0;break a}h=h.return}if(null===T)throw Error(m(160));Di(f,g,e);T=null;za=!1;var k=e.alternate;null!==k&&(k.return=null);e.return=null}catch(n){G(e,b,n)}}if(b.subtreeFlags&12854)for(b=b.child;null!==b;)Fi(b,a),b=b.sibling}function Fi(a,b,c){var d=a.alternate;c=a.flags;switch(a.tag){case 0:case 11:case 14:case 15:Aa(b,a);
Ha(a);if(c&4){try{Gc(3,a,a.return),Id(3,a)}catch(I){G(a,a.return,I)}try{Gc(5,a,a.return)}catch(I){G(a,a.return,I)}}break;case 1:Aa(b,a);Ha(a);c&512&&null!==d&&Wb(d,d.return);break;case 5:Aa(b,a);Ha(a);c&512&&null!==d&&Wb(d,d.return);if(a.flags&32){var e=a.stateNode;try{Fc(e,"")}catch(I){G(a,a.return,I)}}if(c&4&&(e=a.stateNode,null!=e)){var f=a.memoizedProps,g=null!==d?d.memoizedProps:f,h=a.type,k=a.updateQueue;a.updateQueue=null;if(null!==k)try{"input"===h&&"radio"===f.type&&null!=f.name&&lg(e,f);
qe(h,g);var n=qe(h,f);for(g=0;g<k.length;g+=2){var q=k[g],u=k[g+1];"style"===q?sg(e,u):"dangerouslySetInnerHTML"===q?yi(e,u):"children"===q?Fc(e,u):$d(e,q,u,n)}switch(h){case "input":le(e,f);break;case "textarea":og(e,f);break;case "select":var r=e._wrapperState.wasMultiple;e._wrapperState.wasMultiple=!!f.multiple;var p=f.value;null!=p?Db(e,!!f.multiple,p,!1):r!==!!f.multiple&&(null!=f.defaultValue?Db(e,!!f.multiple,f.defaultValue,!0):Db(e,!!f.multiple,f.multiple?[]:"",!1))}e[uc]=f}catch(I){G(a,a.return,
I)}}break;case 6:Aa(b,a);Ha(a);if(c&4){if(null===a.stateNode)throw Error(m(162));e=a.stateNode;f=a.memoizedProps;try{e.nodeValue=f}catch(I){G(a,a.return,I)}}break;case 3:Aa(b,a);Ha(a);if(c&4&&null!==d&&d.memoizedState.isDehydrated)try{nc(b.containerInfo)}catch(I){G(a,a.return,I)}break;case 4:Aa(b,a);Ha(a);break;case 13:Aa(b,a);Ha(a);e=a.child;e.flags&8192&&(f=null!==e.memoizedState,e.stateNode.isHidden=f,!f||null!==e.alternate&&null!==e.alternate.memoizedState||(Of=P()));c&4&&Ei(a);break;case 22:q=
null!==d&&null!==d.memoizedState;a.mode&1?(X=(n=X)||q,Aa(b,a),X=n):Aa(b,a);Ha(a);if(c&8192){n=null!==a.memoizedState;if((a.stateNode.isHidden=n)&&!q&&0!==(a.mode&1))for(l=a,q=a.child;null!==q;){for(u=l=q;null!==l;){r=l;p=r.child;switch(r.tag){case 0:case 11:case 14:case 15:Gc(4,r,r.return);break;case 1:Wb(r,r.return);var x=r.stateNode;if("function"===typeof x.componentWillUnmount){c=r;b=r.return;try{d=c,x.props=d.memoizedProps,x.state=d.memoizedState,x.componentWillUnmount()}catch(I){G(c,b,I)}}break;
case 5:Wb(r,r.return);break;case 22:if(null!==r.memoizedState){Gi(u);continue}}null!==p?(p.return=r,l=p):Gi(u)}q=q.sibling}a:for(q=null,u=a;;){if(5===u.tag){if(null===q){q=u;try{e=u.stateNode,n?(f=e.style,"function"===typeof f.setProperty?f.setProperty("display","none","important"):f.display="none"):(h=u.stateNode,k=u.memoizedProps.style,g=void 0!==k&&null!==k&&k.hasOwnProperty("display")?k.display:null,h.style.display=rg("display",g))}catch(I){G(a,a.return,I)}}}else if(6===u.tag){if(null===q)try{u.stateNode.nodeValue=
n?"":u.memoizedProps}catch(I){G(a,a.return,I)}}else if((22!==u.tag&&23!==u.tag||null===u.memoizedState||u===a)&&null!==u.child){u.child.return=u;u=u.child;continue}if(u===a)break a;for(;null===u.sibling;){if(null===u.return||u.return===a)break a;q===u&&(q=null);u=u.return}q===u&&(q=null);u.sibling.return=u.return;u=u.sibling}}break;case 19:Aa(b,a);Ha(a);c&4&&Ei(a);break;case 21:break;default:Aa(b,a),Ha(a)}}function Ha(a){var b=a.flags;if(b&2){try{a:{for(var c=a.return;null!==c;){if(Bi(c)){var d=c;
break a}c=c.return}throw Error(m(160));}switch(d.tag){case 5:var e=d.stateNode;d.flags&32&&(Fc(e,""),d.flags&=-33);var f=Ci(a);Nf(a,f,e);break;case 3:case 4:var g=d.stateNode.containerInfo,h=Ci(a);Mf(a,h,g);break;default:throw Error(m(161));}}catch(k){G(a,a.return,k)}a.flags&=-3}b&4096&&(a.flags&=-4097)}function Hk(a,b,c){l=a;Hi(a,b,c)}function Hi(a,b,c){for(var d=0!==(a.mode&1);null!==l;){var e=l,f=e.child;if(22===e.tag&&d){var g=null!==e.memoizedState||Jd;if(!g){var h=e.alternate,k=null!==h&&null!==
h.memoizedState||X;h=Jd;var n=X;Jd=g;if((X=k)&&!n)for(l=e;null!==l;)g=l,k=g.child,22===g.tag&&null!==g.memoizedState?Ii(e):null!==k?(k.return=g,l=k):Ii(e);for(;null!==f;)l=f,Hi(f,b,c),f=f.sibling;l=e;Jd=h;X=n}Ji(a,b,c)}else 0!==(e.subtreeFlags&8772)&&null!==f?(f.return=e,l=f):Ji(a,b,c)}}function Ji(a,b,c){for(;null!==l;){b=l;if(0!==(b.flags&8772)){c=b.alternate;try{if(0!==(b.flags&8772))switch(b.tag){case 0:case 11:case 15:X||Id(5,b);break;case 1:var d=b.stateNode;if(b.flags&4&&!X)if(null===c)d.componentDidMount();
else{var e=b.elementType===b.type?c.memoizedProps:ya(b.type,c.memoizedProps);d.componentDidUpdate(e,c.memoizedState,d.__reactInternalSnapshotBeforeUpdate)}var f=b.updateQueue;null!==f&&Hh(b,f,d);break;case 3:var g=b.updateQueue;if(null!==g){c=null;if(null!==b.child)switch(b.child.tag){case 5:c=b.child.stateNode;break;case 1:c=b.child.stateNode}Hh(b,g,c)}break;case 5:var h=b.stateNode;if(null===c&&b.flags&4){c=h;var k=b.memoizedProps;switch(b.type){case "button":case "input":case "select":case "textarea":k.autoFocus&&
c.focus();break;case "img":k.src&&(c.src=k.src)}}break;case 6:break;case 4:break;case 12:break;case 13:if(null===b.memoizedState){var n=b.alternate;if(null!==n){var q=n.memoizedState;if(null!==q){var p=q.dehydrated;null!==p&&nc(p)}}}break;case 19:case 17:case 21:case 22:case 23:case 25:break;default:throw Error(m(163));}X||b.flags&512&&Lf(b)}catch(r){G(b,b.return,r)}}if(b===a){l=null;break}c=b.sibling;if(null!==c){c.return=b.return;l=c;break}l=b.return}}function Gi(a){for(;null!==l;){var b=l;if(b===
a){l=null;break}var c=b.sibling;if(null!==c){c.return=b.return;l=c;break}l=b.return}}function Ii(a){for(;null!==l;){var b=l;try{switch(b.tag){case 0:case 11:case 15:var c=b.return;try{Id(4,b)}catch(k){G(b,c,k)}break;case 1:var d=b.stateNode;if("function"===typeof d.componentDidMount){var e=b.return;try{d.componentDidMount()}catch(k){G(b,e,k)}}var f=b.return;try{Lf(b)}catch(k){G(b,f,k)}break;case 5:var g=b.return;try{Lf(b)}catch(k){G(b,g,k)}}}catch(k){G(b,b.return,k)}if(b===a){l=null;break}var h=b.sibling;
if(null!==h){h.return=b.return;l=h;break}l=b.return}}function Hc(){Hf=P()+500}function Z(){return 0!==(p&6)?P():-1!==Kd?Kd:Kd=P()}function hb(a){if(0===(a.mode&1))return 1;if(0!==(p&2)&&0!==U)return U&-U;if(null!==Ik.transition)return 0===Ld&&(Ld=Dg()),Ld;a=z;if(0!==a)return a;a=window.event;a=void 0===a?16:Lg(a.type);return a}function xa(a,b,c,d){if(50<Ic)throw Ic=0,Pf=null,Error(m(185));ic(a,c,d);if(0===(p&2)||a!==O)a===O&&(0===(p&2)&&(Md|=c),4===L&&kb(a,U)),ia(a,d),1===c&&0===p&&0===(b.mode&1)&&
(Hc(),md&&db())}function ia(a,b){var c=a.callbackNode;tj(a,b);var d=Vc(a,a===O?U:0);if(0===d)null!==c&&Ki(c),a.callbackNode=null,a.callbackPriority=0;else if(b=d&-d,a.callbackPriority!==b){null!=c&&Ki(c);if(1===b)0===a.tag?jk(Li.bind(null,a)):wh(Li.bind(null,a)),Jk(function(){0===(p&6)&&db()}),c=null;else{switch(Eg(d)){case 1:c=De;break;case 4:c=Mg;break;case 16:c=ad;break;case 536870912:c=Ng;break;default:c=ad}c=Mi(c,Ni.bind(null,a))}a.callbackPriority=b;a.callbackNode=c}}function Ni(a,b){Kd=-1;
Ld=0;if(0!==(p&6))throw Error(m(327));var c=a.callbackNode;if(Xb()&&a.callbackNode!==c)return null;var d=Vc(a,a===O?U:0);if(0===d)return null;if(0!==(d&30)||0!==(d&a.expiredLanes)||b)b=Nd(a,d);else{b=d;var e=p;p|=2;var f=Oi();if(O!==a||U!==b)Ra=null,Hc(),wb(a,b);do try{Kk();break}catch(h){Pi(a,h)}while(1);af();Od.current=f;p=e;null!==H?b=0:(O=null,U=0,b=L)}if(0!==b){2===b&&(e=ve(a),0!==e&&(d=e,b=Qf(a,e)));if(1===b)throw c=Jc,wb(a,0),kb(a,d),ia(a,P()),c;if(6===b)kb(a,d);else{e=a.current.alternate;
if(0===(d&30)&&!Lk(e)&&(b=Nd(a,d),2===b&&(f=ve(a),0!==f&&(d=f,b=Qf(a,f))),1===b))throw c=Jc,wb(a,0),kb(a,d),ia(a,P()),c;a.finishedWork=e;a.finishedLanes=d;switch(b){case 0:case 1:throw Error(m(345));case 2:xb(a,ja,Ra);break;case 3:kb(a,d);if((d&130023424)===d&&(b=Of+500-P(),10<b)){if(0!==Vc(a,0))break;e=a.suspendedLanes;if((e&d)!==d){Z();a.pingedLanes|=a.suspendedLanes&e;break}a.timeoutHandle=Rf(xb.bind(null,a,ja,Ra),b);break}xb(a,ja,Ra);break;case 4:kb(a,d);if((d&4194240)===d)break;b=a.eventTimes;
for(e=-1;0<d;){var g=31-ta(d);f=1<<g;g=b[g];g>e&&(e=g);d&=~f}d=e;d=P()-d;d=(120>d?120:480>d?480:1080>d?1080:1920>d?1920:3E3>d?3E3:4320>d?4320:1960*Mk(d/1960))-d;if(10<d){a.timeoutHandle=Rf(xb.bind(null,a,ja,Ra),d);break}xb(a,ja,Ra);break;case 5:xb(a,ja,Ra);break;default:throw Error(m(329));}}}ia(a,P());return a.callbackNode===c?Ni.bind(null,a):null}function Qf(a,b){var c=Kc;a.current.memoizedState.isDehydrated&&(wb(a,b).flags|=256);a=Nd(a,b);2!==a&&(b=ja,ja=c,null!==b&&Gf(b));return a}function Gf(a){null===
ja?ja=a:ja.push.apply(ja,a)}function Lk(a){for(var b=a;;){if(b.flags&16384){var c=b.updateQueue;if(null!==c&&(c=c.stores,null!==c))for(var d=0;d<c.length;d++){var e=c[d],f=e.getSnapshot;e=e.value;try{if(!ua(f(),e))return!1}catch(g){return!1}}}c=b.child;if(b.subtreeFlags&16384&&null!==c)c.return=b,b=c;else{if(b===a)break;for(;null===b.sibling;){if(null===b.return||b.return===a)return!0;b=b.return}b.sibling.return=b.return;b=b.sibling}}return!0}function kb(a,b){b&=~Sf;b&=~Md;a.suspendedLanes|=b;a.pingedLanes&=
~b;for(a=a.expirationTimes;0<b;){var c=31-ta(b),d=1<<c;a[c]=-1;b&=~d}}function Li(a){if(0!==(p&6))throw Error(m(327));Xb();var b=Vc(a,0);if(0===(b&1))return ia(a,P()),null;var c=Nd(a,b);if(0!==a.tag&&2===c){var d=ve(a);0!==d&&(b=d,c=Qf(a,d))}if(1===c)throw c=Jc,wb(a,0),kb(a,b),ia(a,P()),c;if(6===c)throw Error(m(345));a.finishedWork=a.current.alternate;a.finishedLanes=b;xb(a,ja,Ra);ia(a,P());return null}function Tf(a,b){var c=p;p|=1;try{return a(b)}finally{p=c,0===p&&(Hc(),md&&db())}}function yb(a){null!==
lb&&0===lb.tag&&0===(p&6)&&Xb();var b=p;p|=1;var c=ca.transition,d=z;try{if(ca.transition=null,z=1,a)return a()}finally{z=d,ca.transition=c,p=b,0===(p&6)&&db()}}function wb(a,b){a.finishedWork=null;a.finishedLanes=0;var c=a.timeoutHandle;-1!==c&&(a.timeoutHandle=-1,Nk(c));if(null!==H)for(c=H.return;null!==c;){var d=c;Ve(d);switch(d.tag){case 1:d=d.type.childContextTypes;null!==d&&void 0!==d&&(v(S),v(J));break;case 3:Tb();v(S);v(J);jf();break;case 5:hf(d);break;case 4:Tb();break;case 13:v(F);break;
case 19:v(F);break;case 10:cf(d.type._context);break;case 22:case 23:ba=Ga.current,v(Ga)}c=c.return}O=a;H=a=eb(a.current,null);U=ba=b;L=0;Jc=null;Sf=Md=ra=0;ja=Kc=null;if(null!==tb){for(b=0;b<tb.length;b++)if(c=tb[b],d=c.interleaved,null!==d){c.interleaved=null;var e=d.next,f=c.pending;if(null!==f){var g=f.next;f.next=e;d.next=g}c.pending=d}tb=null}return a}function Pi(a,b){do{var c=H;try{af();yd.current=zd;if(Ad){for(var d=C.memoizedState;null!==d;){var e=d.queue;null!==e&&(e.pending=null);d=d.next}Ad=
!1}vb=0;N=K=C=null;zc=!1;Ac=0;Uf.current=null;if(null===c||null===c.return){L=1;Jc=b;H=null;break}a:{var f=a,g=c.return,h=c,k=b;b=U;h.flags|=32768;if(null!==k&&"object"===typeof k&&"function"===typeof k.then){var n=k,l=h,p=l.tag;if(0===(l.mode&1)&&(0===p||11===p||15===p)){var r=l.alternate;r?(l.updateQueue=r.updateQueue,l.memoizedState=r.memoizedState,l.lanes=r.lanes):(l.updateQueue=null,l.memoizedState=null)}var v=ji(g);if(null!==v){v.flags&=-257;ki(v,g,h,f,b);v.mode&1&&ii(f,n,b);b=v;k=n;var x=b.updateQueue;
if(null===x){var z=new Set;z.add(k);b.updateQueue=z}else x.add(k);break a}else{if(0===(b&1)){ii(f,n,b);Ef();break a}k=Error(m(426))}}else if(D&&h.mode&1){var y=ji(g);if(null!==y){0===(y.flags&65536)&&(y.flags|=256);ki(y,g,h,f,b);Ye(Ub(k,h));break a}}f=k=Ub(k,h);4!==L&&(L=2);null===Kc?Kc=[f]:Kc.push(f);f=g;do{switch(f.tag){case 3:f.flags|=65536;b&=-b;f.lanes|=b;var w=gi(f,k,b);Gh(f,w);break a;case 1:h=k;var A=f.type,t=f.stateNode;if(0===(f.flags&128)&&("function"===typeof A.getDerivedStateFromError||
null!==t&&"function"===typeof t.componentDidCatch&&(null===ib||!ib.has(t)))){f.flags|=65536;b&=-b;f.lanes|=b;var B=hi(f,h,b);Gh(f,B);break a}}f=f.return}while(null!==f)}Qi(c)}catch(ma){b=ma;H===c&&null!==c&&(H=c=c.return);continue}break}while(1)}function Oi(){var a=Od.current;Od.current=zd;return null===a?zd:a}function Ef(){if(0===L||3===L||2===L)L=4;null===O||0===(ra&268435455)&&0===(Md&268435455)||kb(O,U)}function Nd(a,b){var c=p;p|=2;var d=Oi();if(O!==a||U!==b)Ra=null,wb(a,b);do try{Ok();break}catch(e){Pi(a,
e)}while(1);af();p=c;Od.current=d;if(null!==H)throw Error(m(261));O=null;U=0;return L}function Ok(){for(;null!==H;)Ri(H)}function Kk(){for(;null!==H&&!Pk();)Ri(H)}function Ri(a){var b=Qk(a.alternate,a,ba);a.memoizedProps=a.pendingProps;null===b?Qi(a):H=b;Uf.current=null}function Qi(a){var b=a;do{var c=b.alternate;a=b.return;if(0===(b.flags&32768)){if(c=xk(c,b,ba),null!==c){H=c;return}}else{c=Bk(c,b);if(null!==c){c.flags&=32767;H=c;return}if(null!==a)a.flags|=32768,a.subtreeFlags=0,a.deletions=null;
else{L=6;H=null;return}}b=b.sibling;if(null!==b){H=b;return}H=b=a}while(null!==b);0===L&&(L=5)}function xb(a,b,c){var d=z,e=ca.transition;try{ca.transition=null,z=1,Rk(a,b,c,d)}finally{ca.transition=e,z=d}return null}function Rk(a,b,c,d){do Xb();while(null!==lb);if(0!==(p&6))throw Error(m(327));c=a.finishedWork;var e=a.finishedLanes;if(null===c)return null;a.finishedWork=null;a.finishedLanes=0;if(c===a.current)throw Error(m(177));a.callbackNode=null;a.callbackPriority=0;var f=c.lanes|c.childLanes;
uj(a,f);a===O&&(H=O=null,U=0);0===(c.subtreeFlags&2064)&&0===(c.flags&2064)||Pd||(Pd=!0,Mi(ad,function(){Xb();return null}));f=0!==(c.flags&15990);if(0!==(c.subtreeFlags&15990)||f){f=ca.transition;ca.transition=null;var g=z;z=1;var h=p;p|=4;Uf.current=null;Ck(a,c);Fi(c,a);Tj(Kf);Zc=!!Jf;Kf=Jf=null;a.current=c;Hk(c,a,e);Sk();p=h;z=g;ca.transition=f}else a.current=c;Pd&&(Pd=!1,lb=a,Qd=e);f=a.pendingLanes;0===f&&(ib=null);oj(c.stateNode,d);ia(a,P());if(null!==b)for(d=a.onRecoverableError,c=0;c<b.length;c++)e=
b[c],d(e.value,{componentStack:e.stack,digest:e.digest});if(Ed)throw Ed=!1,a=xf,xf=null,a;0!==(Qd&1)&&0!==a.tag&&Xb();f=a.pendingLanes;0!==(f&1)?a===Pf?Ic++:(Ic=0,Pf=a):Ic=0;db();return null}function Xb(){if(null!==lb){var a=Eg(Qd),b=ca.transition,c=z;try{ca.transition=null;z=16>a?16:a;if(null===lb)var d=!1;else{a=lb;lb=null;Qd=0;if(0!==(p&6))throw Error(m(331));var e=p;p|=4;for(l=a.current;null!==l;){var f=l,g=f.child;if(0!==(l.flags&16)){var h=f.deletions;if(null!==h){for(var k=0;k<h.length;k++){var n=
h[k];for(l=n;null!==l;){var q=l;switch(q.tag){case 0:case 11:case 15:Gc(8,q,f)}var u=q.child;if(null!==u)u.return=q,l=u;else for(;null!==l;){q=l;var r=q.sibling,v=q.return;Ai(q);if(q===n){l=null;break}if(null!==r){r.return=v;l=r;break}l=v}}}var x=f.alternate;if(null!==x){var y=x.child;if(null!==y){x.child=null;do{var C=y.sibling;y.sibling=null;y=C}while(null!==y)}}l=f}}if(0!==(f.subtreeFlags&2064)&&null!==g)g.return=f,l=g;else b:for(;null!==l;){f=l;if(0!==(f.flags&2048))switch(f.tag){case 0:case 11:case 15:Gc(9,
f,f.return)}var w=f.sibling;if(null!==w){w.return=f.return;l=w;break b}l=f.return}}var A=a.current;for(l=A;null!==l;){g=l;var t=g.child;if(0!==(g.subtreeFlags&2064)&&null!==t)t.return=g,l=t;else b:for(g=A;null!==l;){h=l;if(0!==(h.flags&2048))try{switch(h.tag){case 0:case 11:case 15:Id(9,h)}}catch(ma){G(h,h.return,ma)}if(h===g){l=null;break b}var B=h.sibling;if(null!==B){B.return=h.return;l=B;break b}l=h.return}}p=e;db();if(Ca&&"function"===typeof Ca.onPostCommitFiberRoot)try{Ca.onPostCommitFiberRoot(Uc,
a)}catch(ma){}d=!0}return d}finally{z=c,ca.transition=b}}return!1}function Si(a,b,c){b=Ub(c,b);b=gi(a,b,1);a=fb(a,b,1);b=Z();null!==a&&(ic(a,1,b),ia(a,b))}function G(a,b,c){if(3===a.tag)Si(a,a,c);else for(;null!==b;){if(3===b.tag){Si(b,a,c);break}else if(1===b.tag){var d=b.stateNode;if("function"===typeof b.type.getDerivedStateFromError||"function"===typeof d.componentDidCatch&&(null===ib||!ib.has(d))){a=Ub(c,a);a=hi(b,a,1);b=fb(b,a,1);a=Z();null!==b&&(ic(b,1,a),ia(b,a));break}}b=b.return}}function sk(a,
b,c){var d=a.pingCache;null!==d&&d.delete(b);b=Z();a.pingedLanes|=a.suspendedLanes&c;O===a&&(U&c)===c&&(4===L||3===L&&(U&130023424)===U&&500>P()-Of?wb(a,0):Sf|=c);ia(a,b)}function Ti(a,b){0===b&&(0===(a.mode&1)?b=1:(b=Rd,Rd<<=1,0===(Rd&130023424)&&(Rd=4194304)));var c=Z();a=Oa(a,b);null!==a&&(ic(a,b,c),ia(a,c))}function vk(a){var b=a.memoizedState,c=0;null!==b&&(c=b.retryLane);Ti(a,c)}function Gk(a,b){var c=0;switch(a.tag){case 13:var d=a.stateNode;var e=a.memoizedState;null!==e&&(c=e.retryLane);
break;case 19:d=a.stateNode;break;default:throw Error(m(314));}null!==d&&d.delete(b);Ti(a,c)}function Mi(a,b){return xh(a,b)}function Tk(a,b,c,d){this.tag=a;this.key=c;this.sibling=this.child=this.return=this.stateNode=this.type=this.elementType=null;this.index=0;this.ref=null;this.pendingProps=b;this.dependencies=this.memoizedState=this.updateQueue=this.memoizedProps=null;this.mode=d;this.subtreeFlags=this.flags=0;this.deletions=null;this.childLanes=this.lanes=0;this.alternate=null}function yf(a){a=
a.prototype;return!(!a||!a.isReactComponent)}function Uk(a){if("function"===typeof a)return yf(a)?1:0;if(void 0!==a&&null!==a){a=a.$$typeof;if(a===ie)return 11;if(a===je)return 14}return 2}function eb(a,b){var c=a.alternate;null===c?(c=pa(a.tag,b,a.key,a.mode),c.elementType=a.elementType,c.type=a.type,c.stateNode=a.stateNode,c.alternate=a,a.alternate=c):(c.pendingProps=b,c.type=a.type,c.flags=0,c.subtreeFlags=0,c.deletions=null);c.flags=a.flags&14680064;c.childLanes=a.childLanes;c.lanes=a.lanes;c.child=
a.child;c.memoizedProps=a.memoizedProps;c.memoizedState=a.memoizedState;c.updateQueue=a.updateQueue;b=a.dependencies;c.dependencies=null===b?null:{lanes:b.lanes,firstContext:b.firstContext};c.sibling=a.sibling;c.index=a.index;c.ref=a.ref;return c}function rd(a,b,c,d,e,f){var g=2;d=a;if("function"===typeof a)yf(a)&&(g=1);else if("string"===typeof a)g=5;else a:switch(a){case Bb:return sb(c.children,e,f,b);case fe:g=8;e|=8;break;case ee:return a=pa(12,c,b,e|2),a.elementType=ee,a.lanes=f,a;case ge:return a=
pa(13,c,b,e),a.elementType=ge,a.lanes=f,a;case he:return a=pa(19,c,b,e),a.elementType=he,a.lanes=f,a;case Ui:return Gd(c,e,f,b);default:if("object"===typeof a&&null!==a)switch(a.$$typeof){case hg:g=10;break a;case gg:g=9;break a;case ie:g=11;break a;case je:g=14;break a;case Ta:g=16;d=null;break a}throw Error(m(130,null==a?a:typeof a,""));}b=pa(g,c,b,e);b.elementType=a;b.type=d;b.lanes=f;return b}function sb(a,b,c,d){a=pa(7,a,d,b);a.lanes=c;return a}function Gd(a,b,c,d){a=pa(22,a,d,b);a.elementType=
Ui;a.lanes=c;a.stateNode={isHidden:!1};return a}function Ze(a,b,c){a=pa(6,a,null,b);a.lanes=c;return a}function $e(a,b,c){b=pa(4,null!==a.children?a.children:[],a.key,b);b.lanes=c;b.stateNode={containerInfo:a.containerInfo,pendingChildren:null,implementation:a.implementation};return b}function Vk(a,b,c,d,e){this.tag=b;this.containerInfo=a;this.finishedWork=this.pingCache=this.current=this.pendingChildren=null;this.timeoutHandle=-1;this.callbackNode=this.pendingContext=this.context=null;this.callbackPriority=
0;this.eventTimes=we(0);this.expirationTimes=we(-1);this.entangledLanes=this.finishedLanes=this.mutableReadLanes=this.expiredLanes=this.pingedLanes=this.suspendedLanes=this.pendingLanes=0;this.entanglements=we(0);this.identifierPrefix=d;this.onRecoverableError=e;this.mutableSourceEagerHydrationData=null}function Vf(a,b,c,d,e,f,g,h,k,l){a=new Vk(a,b,c,h,k);1===b?(b=1,!0===f&&(b|=8)):b=0;f=pa(3,null,null,b);a.current=f;f.stateNode=a;f.memoizedState={element:d,isDehydrated:c,cache:null,transitions:null,
pendingSuspenseBoundaries:null};ff(f);return a}function Wk(a,b,c){var d=3<arguments.length&&void 0!==arguments[3]?arguments[3]:null;return{$$typeof:Cb,key:null==d?null:""+d,children:a,containerInfo:b,implementation:c}}function Vi(a){if(!a)return cb;a=a._reactInternals;a:{if(nb(a)!==a||1!==a.tag)throw Error(m(170));var b=a;do{switch(b.tag){case 3:b=b.stateNode.context;break a;case 1:if(ea(b.type)){b=b.stateNode.__reactInternalMemoizedMergedChildContext;break a}}b=b.return}while(null!==b);throw Error(m(171));
}if(1===a.tag){var c=a.type;if(ea(c))return uh(a,c,b)}return b}function Wi(a,b,c,d,e,f,g,h,k,l){a=Vf(c,d,!0,a,e,f,g,h,k);a.context=Vi(null);c=a.current;d=Z();e=hb(c);f=Pa(d,e);f.callback=void 0!==b&&null!==b?b:null;fb(c,f,e);a.current.lanes=e;ic(a,e,d);ia(a,d);return a}function Sd(a,b,c,d){var e=b.current,f=Z(),g=hb(e);c=Vi(c);null===b.context?b.context=c:b.pendingContext=c;b=Pa(f,g);b.payload={element:a};d=void 0===d?null:d;null!==d&&(b.callback=d);a=fb(e,b,g);null!==a&&(xa(a,e,g,f),vd(a,e,g));return g}
function Td(a){a=a.current;if(!a.child)return null;switch(a.child.tag){case 5:return a.child.stateNode;default:return a.child.stateNode}}function Xi(a,b){a=a.memoizedState;if(null!==a&&null!==a.dehydrated){var c=a.retryLane;a.retryLane=0!==c&&c<b?c:b}}function Wf(a,b){Xi(a,b);(a=a.alternate)&&Xi(a,b)}function Xk(a){a=Bg(a);return null===a?null:a.stateNode}function Yk(a){return null}function Xf(a){this._internalRoot=a}function Ud(a){this._internalRoot=a}function Yf(a){return!(!a||1!==a.nodeType&&9!==
a.nodeType&&11!==a.nodeType)}function Vd(a){return!(!a||1!==a.nodeType&&9!==a.nodeType&&11!==a.nodeType&&(8!==a.nodeType||" react-mount-point-unstable "!==a.nodeValue))}function Yi(){}function Zk(a,b,c,d,e){if(e){if("function"===typeof d){var f=d;d=function(){var a=Td(g);f.call(a)}}var g=Wi(b,d,a,0,null,!1,!1,"",Yi);a._reactRootContainer=g;a[Ja]=g.current;sc(8===a.nodeType?a.parentNode:a);yb();return g}for(;e=a.lastChild;)a.removeChild(e);if("function"===typeof d){var h=d;d=function(){var a=Td(k);
h.call(a)}}var k=Vf(a,0,!1,null,null,!1,!1,"",Yi);a._reactRootContainer=k;a[Ja]=k.current;sc(8===a.nodeType?a.parentNode:a);yb(function(){Sd(b,k,c,d)});return k}function Wd(a,b,c,d,e){var f=c._reactRootContainer;if(f){var g=f;if("function"===typeof e){var h=e;e=function(){var a=Td(g);h.call(a)}}Sd(b,g,a,e)}else g=Zk(c,b,a,e,d);return Td(g)}var cg=new Set,$b={},Ia=!("undefined"===typeof window||"undefined"===typeof window.document||"undefined"===typeof window.document.createElement),Zd=Object.prototype.hasOwnProperty,
cj=/^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/,eg={},dg={},R={};"children dangerouslySetInnerHTML defaultValue defaultChecked innerHTML suppressContentEditableWarning suppressHydrationWarning style".split(" ").forEach(function(a){R[a]=
new Y(a,0,!1,a,null,!1,!1)});[["acceptCharset","accept-charset"],["className","class"],["htmlFor","for"],["httpEquiv","http-equiv"]].forEach(function(a){var b=a[0];R[b]=new Y(b,1,!1,a[1],null,!1,!1)});["contentEditable","draggable","spellCheck","value"].forEach(function(a){R[a]=new Y(a,2,!1,a.toLowerCase(),null,!1,!1)});["autoReverse","externalResourcesRequired","focusable","preserveAlpha"].forEach(function(a){R[a]=new Y(a,2,!1,a,null,!1,!1)});"allowFullScreen async autoFocus autoPlay controls default defer disabled disablePictureInPicture disableRemotePlayback formNoValidate hidden loop noModule noValidate open playsInline readOnly required reversed scoped seamless itemScope".split(" ").forEach(function(a){R[a]=
new Y(a,3,!1,a.toLowerCase(),null,!1,!1)});["checked","multiple","muted","selected"].forEach(function(a){R[a]=new Y(a,3,!0,a,null,!1,!1)});["capture","download"].forEach(function(a){R[a]=new Y(a,4,!1,a,null,!1,!1)});["cols","rows","size","span"].forEach(function(a){R[a]=new Y(a,6,!1,a,null,!1,!1)});["rowSpan","start"].forEach(function(a){R[a]=new Y(a,5,!1,a.toLowerCase(),null,!1,!1)});var Zf=/[\-:]([a-z])/g,$f=function(a){return a[1].toUpperCase()};"accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(a){var b=
a.replace(Zf,$f);R[b]=new Y(b,1,!1,a,null,!1,!1)});"xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(a){var b=a.replace(Zf,$f);R[b]=new Y(b,1,!1,a,"http://www.w3.org/1999/xlink",!1,!1)});["xml:base","xml:lang","xml:space"].forEach(function(a){var b=a.replace(Zf,$f);R[b]=new Y(b,1,!1,a,"http://www.w3.org/XML/1998/namespace",!1,!1)});["tabIndex","crossOrigin"].forEach(function(a){R[a]=new Y(a,1,!1,a.toLowerCase(),null,!1,!1)});R.xlinkHref=new Y("xlinkHref",
1,!1,"xlink:href","http://www.w3.org/1999/xlink",!0,!1);["src","href","action","formAction"].forEach(function(a){R[a]=new Y(a,1,!1,a.toLowerCase(),null,!0,!0)});var Sa=zb.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED,sd=Symbol.for("react.element"),Cb=Symbol.for("react.portal"),Bb=Symbol.for("react.fragment"),fe=Symbol.for("react.strict_mode"),ee=Symbol.for("react.profiler"),hg=Symbol.for("react.provider"),gg=Symbol.for("react.context"),ie=Symbol.for("react.forward_ref"),ge=Symbol.for("react.suspense"),
he=Symbol.for("react.suspense_list"),je=Symbol.for("react.memo"),Ta=Symbol.for("react.lazy");Symbol.for("react.scope");Symbol.for("react.debug_trace_mode");var Ui=Symbol.for("react.offscreen");Symbol.for("react.legacy_hidden");Symbol.for("react.cache");Symbol.for("react.tracing_marker");var fg=Symbol.iterator,E=Object.assign,ae,ce=!1,cc=Array.isArray,Xd,yi=function(a){return"undefined"!==typeof MSApp&&MSApp.execUnsafeLocalFunction?function(b,c,d,e){MSApp.execUnsafeLocalFunction(function(){return a(b,
c,d,e)})}:a}(function(a,b){if("http://www.w3.org/2000/svg"!==a.namespaceURI||"innerHTML"in a)a.innerHTML=b;else{Xd=Xd||document.createElement("div");Xd.innerHTML="<svg>"+b.valueOf().toString()+"</svg>";for(b=Xd.firstChild;a.firstChild;)a.removeChild(a.firstChild);for(;b.firstChild;)a.appendChild(b.firstChild)}}),Fc=function(a,b){if(b){var c=a.firstChild;if(c&&c===a.lastChild&&3===c.nodeType){c.nodeValue=b;return}}a.textContent=b},dc={animationIterationCount:!0,aspectRatio:!0,borderImageOutset:!0,
borderImageSlice:!0,borderImageWidth:!0,boxFlex:!0,boxFlexGroup:!0,boxOrdinalGroup:!0,columnCount:!0,columns:!0,flex:!0,flexGrow:!0,flexPositive:!0,flexShrink:!0,flexNegative:!0,flexOrder:!0,gridArea:!0,gridRow:!0,gridRowEnd:!0,gridRowSpan:!0,gridRowStart:!0,gridColumn:!0,gridColumnEnd:!0,gridColumnSpan:!0,gridColumnStart:!0,fontWeight:!0,lineClamp:!0,lineHeight:!0,opacity:!0,order:!0,orphans:!0,tabSize:!0,widows:!0,zIndex:!0,zoom:!0,fillOpacity:!0,floodOpacity:!0,stopOpacity:!0,strokeDasharray:!0,
strokeDashoffset:!0,strokeMiterlimit:!0,strokeOpacity:!0,strokeWidth:!0},$k=["Webkit","ms","Moz","O"];Object.keys(dc).forEach(function(a){$k.forEach(function(b){b=b+a.charAt(0).toUpperCase()+a.substring(1);dc[b]=dc[a]})});var ij=E({menuitem:!0},{area:!0,base:!0,br:!0,col:!0,embed:!0,hr:!0,img:!0,input:!0,keygen:!0,link:!0,meta:!0,param:!0,source:!0,track:!0,wbr:!0}),ze=null,se=null,Eb=null,Fb=null,xg=function(a,b){return a(b)},yg=function(){},te=!1,Oe=!1;if(Ia)try{var Lc={};Object.defineProperty(Lc,
"passive",{get:function(){Oe=!0}});window.addEventListener("test",Lc,Lc);window.removeEventListener("test",Lc,Lc)}catch(a){Oe=!1}var kj=function(a,b,c,d,e,f,g,h,k){var l=Array.prototype.slice.call(arguments,3);try{b.apply(c,l)}catch(q){this.onError(q)}},gc=!1,Sc=null,Tc=!1,ue=null,lj={onError:function(a){gc=!0;Sc=a}},Ba=zb.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.Scheduler,Jg=Ba.unstable_scheduleCallback,Kg=Ba.unstable_NormalPriority,xh=Jg,Ki=Ba.unstable_cancelCallback,Pk=Ba.unstable_shouldYield,
Sk=Ba.unstable_requestPaint,P=Ba.unstable_now,Dj=Ba.unstable_getCurrentPriorityLevel,De=Ba.unstable_ImmediatePriority,Mg=Ba.unstable_UserBlockingPriority,ad=Kg,Ej=Ba.unstable_LowPriority,Ng=Ba.unstable_IdlePriority,Uc=null,Ca=null,ta=Math.clz32?Math.clz32:pj,qj=Math.log,rj=Math.LN2,Wc=64,Rd=4194304,z=0,Ae=!1,Yc=[],Va=null,Wa=null,Xa=null,jc=new Map,kc=new Map,Ya=[],Bj="mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" "),
Gb=Sa.ReactCurrentBatchConfig,Zc=!0,$c=null,Za=null,Ee=null,bd=null,Yb={eventPhase:0,bubbles:0,cancelable:0,timeStamp:function(a){return a.timeStamp||Date.now()},defaultPrevented:0,isTrusted:0},He=ka(Yb),Mc=E({},Yb,{view:0,detail:0}),ak=ka(Mc),ag,bg,Nc,Yd=E({},Mc,{screenX:0,screenY:0,clientX:0,clientY:0,pageX:0,pageY:0,ctrlKey:0,shiftKey:0,altKey:0,metaKey:0,getModifierState:Fe,button:0,buttons:0,relatedTarget:function(a){return void 0===a.relatedTarget?a.fromElement===a.srcElement?a.toElement:a.fromElement:
a.relatedTarget},movementX:function(a){if("movementX"in a)return a.movementX;a!==Nc&&(Nc&&"mousemove"===a.type?(ag=a.screenX-Nc.screenX,bg=a.screenY-Nc.screenY):bg=ag=0,Nc=a);return ag},movementY:function(a){return"movementY"in a?a.movementY:bg}}),ih=ka(Yd),al=E({},Yd,{dataTransfer:0}),Wj=ka(al),bl=E({},Mc,{relatedTarget:0}),Pe=ka(bl),cl=E({},Yb,{animationName:0,elapsedTime:0,pseudoElement:0}),Yj=ka(cl),dl=E({},Yb,{clipboardData:function(a){return"clipboardData"in a?a.clipboardData:window.clipboardData}}),
ck=ka(dl),el=E({},Yb,{data:0}),qh=ka(el),fk=qh,fl={Esc:"Escape",Spacebar:" ",Left:"ArrowLeft",Up:"ArrowUp",Right:"ArrowRight",Down:"ArrowDown",Del:"Delete",Win:"OS",Menu:"ContextMenu",Apps:"ContextMenu",Scroll:"ScrollLock",MozPrintableKey:"Unidentified"},gl={8:"Backspace",9:"Tab",12:"Clear",13:"Enter",16:"Shift",17:"Control",18:"Alt",19:"Pause",20:"CapsLock",27:"Escape",32:" ",33:"PageUp",34:"PageDown",35:"End",36:"Home",37:"ArrowLeft",38:"ArrowUp",39:"ArrowRight",40:"ArrowDown",45:"Insert",46:"Delete",
112:"F1",113:"F2",114:"F3",115:"F4",116:"F5",117:"F6",118:"F7",119:"F8",120:"F9",121:"F10",122:"F11",123:"F12",144:"NumLock",145:"ScrollLock",224:"Meta"},Gj={Alt:"altKey",Control:"ctrlKey",Meta:"metaKey",Shift:"shiftKey"},hl=E({},Mc,{key:function(a){if(a.key){var b=fl[a.key]||a.key;if("Unidentified"!==b)return b}return"keypress"===a.type?(a=cd(a),13===a?"Enter":String.fromCharCode(a)):"keydown"===a.type||"keyup"===a.type?gl[a.keyCode]||"Unidentified":""},code:0,location:0,ctrlKey:0,shiftKey:0,altKey:0,
metaKey:0,repeat:0,locale:0,getModifierState:Fe,charCode:function(a){return"keypress"===a.type?cd(a):0},keyCode:function(a){return"keydown"===a.type||"keyup"===a.type?a.keyCode:0},which:function(a){return"keypress"===a.type?cd(a):"keydown"===a.type||"keyup"===a.type?a.keyCode:0}}),Vj=ka(hl),il=E({},Yd,{pointerId:0,width:0,height:0,pressure:0,tangentialPressure:0,tiltX:0,tiltY:0,twist:0,pointerType:0,isPrimary:0}),nh=ka(il),jl=E({},Mc,{touches:0,targetTouches:0,changedTouches:0,altKey:0,metaKey:0,
ctrlKey:0,shiftKey:0,getModifierState:Fe}),Xj=ka(jl),kl=E({},Yb,{propertyName:0,elapsedTime:0,pseudoElement:0}),Zj=ka(kl),ll=E({},Yd,{deltaX:function(a){return"deltaX"in a?a.deltaX:"wheelDeltaX"in a?-a.wheelDeltaX:0},deltaY:function(a){return"deltaY"in a?a.deltaY:"wheelDeltaY"in a?-a.wheelDeltaY:"wheelDelta"in a?-a.wheelDelta:0},deltaZ:0,deltaMode:0}),bk=ka(ll),Hj=[9,13,27,32],Ge=Ia&&"CompositionEvent"in window,Oc=null;Ia&&"documentMode"in document&&(Oc=document.documentMode);var ek=Ia&&"TextEvent"in
window&&!Oc,Ug=Ia&&(!Ge||Oc&&8<Oc&&11>=Oc),Tg=String.fromCharCode(32),Sg=!1,Hb=!1,Kj={color:!0,date:!0,datetime:!0,"datetime-local":!0,email:!0,month:!0,number:!0,password:!0,range:!0,search:!0,tel:!0,text:!0,time:!0,url:!0,week:!0},oc=null,pc=null,ph=!1;Ia&&(ph=Lj("input")&&(!document.documentMode||9<document.documentMode));var ua="function"===typeof Object.is?Object.is:Sj,dk=Ia&&"documentMode"in document&&11>=document.documentMode,Jb=null,Ke=null,rc=null,Je=!1,Kb={animationend:gd("Animation","AnimationEnd"),
animationiteration:gd("Animation","AnimationIteration"),animationstart:gd("Animation","AnimationStart"),transitionend:gd("Transition","TransitionEnd")},Le={},eh={};Ia&&(eh=document.createElement("div").style,"AnimationEvent"in window||(delete Kb.animationend.animation,delete Kb.animationiteration.animation,delete Kb.animationstart.animation),"TransitionEvent"in window||delete Kb.transitionend.transition);var jh=hd("animationend"),kh=hd("animationiteration"),lh=hd("animationstart"),mh=hd("transitionend"),
fh=new Map,Zi="abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
(function(){for(var a=0;a<Zi.length;a++){var b=Zi[a],c=b.toLowerCase();b=b[0].toUpperCase()+b.slice(1);$a(c,"on"+b)}$a(jh,"onAnimationEnd");$a(kh,"onAnimationIteration");$a(lh,"onAnimationStart");$a("dblclick","onDoubleClick");$a("focusin","onFocus");$a("focusout","onBlur");$a(mh,"onTransitionEnd")})();Ab("onMouseEnter",["mouseout","mouseover"]);Ab("onMouseLeave",["mouseout","mouseover"]);Ab("onPointerEnter",["pointerout","pointerover"]);Ab("onPointerLeave",["pointerout","pointerover"]);mb("onChange",
"change click focusin focusout input keydown keyup selectionchange".split(" "));mb("onSelect","focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(" "));mb("onBeforeInput",["compositionend","keypress","textInput","paste"]);mb("onCompositionEnd","compositionend focusout keydown keypress keyup mousedown".split(" "));mb("onCompositionStart","compositionstart focusout keydown keypress keyup mousedown".split(" "));mb("onCompositionUpdate","compositionupdate focusout keydown keypress keyup mousedown".split(" "));
var Ec="abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "),Uj=new Set("cancel close invalid load scroll toggle".split(" ").concat(Ec)),id="_reactListening"+Math.random().toString(36).slice(2),gk=/\r\n?/g,hk=/\u0000|\uFFFD/g,Jf=null,Kf=null,Rf="function"===typeof setTimeout?setTimeout:void 0,Nk="function"===typeof clearTimeout?
clearTimeout:void 0,$i="function"===typeof Promise?Promise:void 0,Jk="function"===typeof queueMicrotask?queueMicrotask:"undefined"!==typeof $i?function(a){return $i.resolve(null).then(a).catch(ik)}:Rf,Zb=Math.random().toString(36).slice(2),Da="__reactFiber$"+Zb,uc="__reactProps$"+Zb,Ja="__reactContainer$"+Zb,Me="__reactEvents$"+Zb,Dk="__reactListeners$"+Zb,Ek="__reactHandles$"+Zb,Se=[],Mb=-1,cb={},J=bb(cb),S=bb(!1),pb=cb,La=null,md=!1,Te=!1,Ob=[],Pb=0,od=null,nd=0,na=[],oa=0,rb=null,Ma=1,Na="",la=
null,fa=null,D=!1,wa=null,Ik=Sa.ReactCurrentBatchConfig,Vb=Dh(!0),li=Dh(!1),ud=bb(null),td=null,Rb=null,bf=null,tb=null,kk=Oa,gb=!1,wc={},Ea=bb(wc),yc=bb(wc),xc=bb(wc),F=bb(0),kf=[],yd=Sa.ReactCurrentDispatcher,sf=Sa.ReactCurrentBatchConfig,vb=0,C=null,K=null,N=null,Ad=!1,zc=!1,Ac=0,ml=0,zd={readContext:qa,useCallback:V,useContext:V,useEffect:V,useImperativeHandle:V,useInsertionEffect:V,useLayoutEffect:V,useMemo:V,useReducer:V,useRef:V,useState:V,useDebugValue:V,useDeferredValue:V,useTransition:V,
useMutableSource:V,useSyncExternalStore:V,useId:V,unstable_isNewReconciler:!1},lk={readContext:qa,useCallback:function(a,b){Fa().memoizedState=[a,void 0===b?null:b];return a},useContext:qa,useEffect:Sh,useImperativeHandle:function(a,b,c){c=null!==c&&void 0!==c?c.concat([a]):null;return Bd(4194308,4,Vh.bind(null,b,a),c)},useLayoutEffect:function(a,b){return Bd(4194308,4,a,b)},useInsertionEffect:function(a,b){return Bd(4,2,a,b)},useMemo:function(a,b){var c=Fa();b=void 0===b?null:b;a=a();c.memoizedState=
[a,b];return a},useReducer:function(a,b,c){var d=Fa();b=void 0!==c?c(b):b;d.memoizedState=d.baseState=b;a={pending:null,interleaved:null,lanes:0,dispatch:null,lastRenderedReducer:a,lastRenderedState:b};d.queue=a;a=a.dispatch=qk.bind(null,C,a);return[d.memoizedState,a]},useRef:function(a){var b=Fa();a={current:a};return b.memoizedState=a},useState:Qh,useDebugValue:rf,useDeferredValue:function(a){return Fa().memoizedState=a},useTransition:function(){var a=Qh(!1),b=a[0];a=pk.bind(null,a[1]);Fa().memoizedState=
a;return[b,a]},useMutableSource:function(a,b,c){},useSyncExternalStore:function(a,b,c){var d=C,e=Fa();if(D){if(void 0===c)throw Error(m(407));c=c()}else{c=b();if(null===O)throw Error(m(349));0!==(vb&30)||Nh(d,b,c)}e.memoizedState=c;var f={value:c,getSnapshot:b};e.queue=f;Sh(Lh.bind(null,d,f,a),[a]);d.flags|=2048;Cc(9,Mh.bind(null,d,f,c,b),void 0,null);return c},useId:function(){var a=Fa(),b=O.identifierPrefix;if(D){var c=Na;var d=Ma;c=(d&~(1<<32-ta(d)-1)).toString(32)+c;b=":"+b+"R"+c;c=Ac++;0<c&&
(b+="H"+c.toString(32));b+=":"}else c=ml++,b=":"+b+"r"+c.toString(32)+":";return a.memoizedState=b},unstable_isNewReconciler:!1},mk={readContext:qa,useCallback:Xh,useContext:qa,useEffect:qf,useImperativeHandle:Wh,useInsertionEffect:Th,useLayoutEffect:Uh,useMemo:Yh,useReducer:of,useRef:Rh,useState:function(a){return of(Bc)},useDebugValue:rf,useDeferredValue:function(a){var b=sa();return Zh(b,K.memoizedState,a)},useTransition:function(){var a=of(Bc)[0],b=sa().memoizedState;return[a,b]},useMutableSource:Jh,
useSyncExternalStore:Kh,useId:$h,unstable_isNewReconciler:!1},nk={readContext:qa,useCallback:Xh,useContext:qa,useEffect:qf,useImperativeHandle:Wh,useInsertionEffect:Th,useLayoutEffect:Uh,useMemo:Yh,useReducer:pf,useRef:Rh,useState:function(a){return pf(Bc)},useDebugValue:rf,useDeferredValue:function(a){var b=sa();return null===K?b.memoizedState=a:Zh(b,K.memoizedState,a)},useTransition:function(){var a=pf(Bc)[0],b=sa().memoizedState;return[a,b]},useMutableSource:Jh,useSyncExternalStore:Kh,useId:$h,
unstable_isNewReconciler:!1},Dd={isMounted:function(a){return(a=a._reactInternals)?nb(a)===a:!1},enqueueSetState:function(a,b,c){a=a._reactInternals;var d=Z(),e=hb(a),f=Pa(d,e);f.payload=b;void 0!==c&&null!==c&&(f.callback=c);b=fb(a,f,e);null!==b&&(xa(b,a,e,d),vd(b,a,e))},enqueueReplaceState:function(a,b,c){a=a._reactInternals;var d=Z(),e=hb(a),f=Pa(d,e);f.tag=1;f.payload=b;void 0!==c&&null!==c&&(f.callback=c);b=fb(a,f,e);null!==b&&(xa(b,a,e,d),vd(b,a,e))},enqueueForceUpdate:function(a,b){a=a._reactInternals;
var c=Z(),d=hb(a),e=Pa(c,d);e.tag=2;void 0!==b&&null!==b&&(e.callback=b);b=fb(a,e,d);null!==b&&(xa(b,a,d,c),vd(b,a,d))}},rk="function"===typeof WeakMap?WeakMap:Map,tk=Sa.ReactCurrentOwner,ha=!1,Cf={dehydrated:null,treeContext:null,retryLane:0};var zk=function(a,b,c,d){for(c=b.child;null!==c;){if(5===c.tag||6===c.tag)a.appendChild(c.stateNode);else if(4!==c.tag&&null!==c.child){c.child.return=c;c=c.child;continue}if(c===b)break;for(;null===c.sibling;){if(null===c.return||c.return===b)return;c=c.return}c.sibling.return=
c.return;c=c.sibling}};var xi=function(a,b){};var yk=function(a,b,c,d,e){var f=a.memoizedProps;if(f!==d){a=b.stateNode;ub(Ea.current);e=null;switch(c){case "input":f=ke(a,f);d=ke(a,d);e=[];break;case "select":f=E({},f,{value:void 0});d=E({},d,{value:void 0});e=[];break;case "textarea":f=ne(a,f);d=ne(a,d);e=[];break;default:"function"!==typeof f.onClick&&"function"===typeof d.onClick&&(a.onclick=kd)}pe(c,d);var g;c=null;for(l in f)if(!d.hasOwnProperty(l)&&f.hasOwnProperty(l)&&null!=f[l])if("style"===
l){var h=f[l];for(g in h)h.hasOwnProperty(g)&&(c||(c={}),c[g]="")}else"dangerouslySetInnerHTML"!==l&&"children"!==l&&"suppressContentEditableWarning"!==l&&"suppressHydrationWarning"!==l&&"autoFocus"!==l&&($b.hasOwnProperty(l)?e||(e=[]):(e=e||[]).push(l,null));for(l in d){var k=d[l];h=null!=f?f[l]:void 0;if(d.hasOwnProperty(l)&&k!==h&&(null!=k||null!=h))if("style"===l)if(h){for(g in h)!h.hasOwnProperty(g)||k&&k.hasOwnProperty(g)||(c||(c={}),c[g]="");for(g in k)k.hasOwnProperty(g)&&h[g]!==k[g]&&(c||
(c={}),c[g]=k[g])}else c||(e||(e=[]),e.push(l,c)),c=k;else"dangerouslySetInnerHTML"===l?(k=k?k.__html:void 0,h=h?h.__html:void 0,null!=k&&h!==k&&(e=e||[]).push(l,k)):"children"===l?"string"!==typeof k&&"number"!==typeof k||(e=e||[]).push(l,""+k):"suppressContentEditableWarning"!==l&&"suppressHydrationWarning"!==l&&($b.hasOwnProperty(l)?(null!=k&&"onScroll"===l&&B("scroll",a),e||h===k||(e=[])):(e=e||[]).push(l,k))}c&&(e=e||[]).push("style",c);var l=e;if(b.updateQueue=l)b.flags|=4}};var Ak=function(a,
b,c,d){c!==d&&(b.flags|=4)};var Jd=!1,X=!1,Fk="function"===typeof WeakSet?WeakSet:Set,l=null,zi=!1,T=null,za=!1,Mk=Math.ceil,Od=Sa.ReactCurrentDispatcher,Uf=Sa.ReactCurrentOwner,ca=Sa.ReactCurrentBatchConfig,p=0,O=null,H=null,U=0,ba=0,Ga=bb(0),L=0,Jc=null,ra=0,Md=0,Sf=0,Kc=null,ja=null,Of=0,Hf=Infinity,Ra=null,Ed=!1,xf=null,ib=null,Pd=!1,lb=null,Qd=0,Ic=0,Pf=null,Kd=-1,Ld=0;var Qk=function(a,b,c){if(null!==a)if(a.memoizedProps!==b.pendingProps||S.current)ha=!0;else{if(0===(a.lanes&c)&&0===(b.flags&
128))return ha=!1,wk(a,b,c);ha=0!==(a.flags&131072)?!0:!1}else ha=!1,D&&0!==(b.flags&1048576)&&yh(b,nd,b.index);b.lanes=0;switch(b.tag){case 2:var d=b.type;Fd(a,b);a=b.pendingProps;var e=Nb(b,J.current);Sb(b,c);e=mf(null,b,d,a,e,c);var f=nf();b.flags|=1;"object"===typeof e&&null!==e&&"function"===typeof e.render&&void 0===e.$$typeof?(b.tag=1,b.memoizedState=null,b.updateQueue=null,ea(d)?(f=!0,ld(b)):f=!1,b.memoizedState=null!==e.state&&void 0!==e.state?e.state:null,ff(b),e.updater=Dd,b.stateNode=
e,e._reactInternals=b,uf(b,d,a,c),b=Af(null,b,d,!0,f,c)):(b.tag=0,D&&f&&Ue(b),aa(null,b,e,c),b=b.child);return b;case 16:d=b.elementType;a:{Fd(a,b);a=b.pendingProps;e=d._init;d=e(d._payload);b.type=d;e=b.tag=Uk(d);a=ya(d,a);switch(e){case 0:b=zf(null,b,d,a,c);break a;case 1:b=ri(null,b,d,a,c);break a;case 11:b=mi(null,b,d,a,c);break a;case 14:b=ni(null,b,d,ya(d.type,a),c);break a}throw Error(m(306,d,""));}return b;case 0:return d=b.type,e=b.pendingProps,e=b.elementType===d?e:ya(d,e),zf(a,b,d,e,c);
case 1:return d=b.type,e=b.pendingProps,e=b.elementType===d?e:ya(d,e),ri(a,b,d,e,c);case 3:a:{si(b);if(null===a)throw Error(m(387));d=b.pendingProps;f=b.memoizedState;e=f.element;Fh(a,b);wd(b,d,null,c);var g=b.memoizedState;d=g.element;if(f.isDehydrated)if(f={element:d,isDehydrated:!1,cache:g.cache,pendingSuspenseBoundaries:g.pendingSuspenseBoundaries,transitions:g.transitions},b.updateQueue.baseState=f,b.memoizedState=f,b.flags&256){e=Ub(Error(m(423)),b);b=ti(a,b,d,c,e);break a}else if(d!==e){e=
Ub(Error(m(424)),b);b=ti(a,b,d,c,e);break a}else for(fa=Ka(b.stateNode.containerInfo.firstChild),la=b,D=!0,wa=null,c=li(b,null,d,c),b.child=c;c;)c.flags=c.flags&-3|4096,c=c.sibling;else{Qb();if(d===e){b=Qa(a,b,c);break a}aa(a,b,d,c)}b=b.child}return b;case 5:return Ih(b),null===a&&Xe(b),d=b.type,e=b.pendingProps,f=null!==a?a.memoizedProps:null,g=e.children,Qe(d,e)?g=null:null!==f&&Qe(d,f)&&(b.flags|=32),qi(a,b),aa(a,b,g,c),b.child;case 6:return null===a&&Xe(b),null;case 13:return ui(a,b,c);case 4:return gf(b,
b.stateNode.containerInfo),d=b.pendingProps,null===a?b.child=Vb(b,null,d,c):aa(a,b,d,c),b.child;case 11:return d=b.type,e=b.pendingProps,e=b.elementType===d?e:ya(d,e),mi(a,b,d,e,c);case 7:return aa(a,b,b.pendingProps,c),b.child;case 8:return aa(a,b,b.pendingProps.children,c),b.child;case 12:return aa(a,b,b.pendingProps.children,c),b.child;case 10:a:{d=b.type._context;e=b.pendingProps;f=b.memoizedProps;g=e.value;y(ud,d._currentValue);d._currentValue=g;if(null!==f)if(ua(f.value,g)){if(f.children===
e.children&&!S.current){b=Qa(a,b,c);break a}}else for(f=b.child,null!==f&&(f.return=b);null!==f;){var h=f.dependencies;if(null!==h){g=f.child;for(var k=h.firstContext;null!==k;){if(k.context===d){if(1===f.tag){k=Pa(-1,c&-c);k.tag=2;var l=f.updateQueue;if(null!==l){l=l.shared;var p=l.pending;null===p?k.next=k:(k.next=p.next,p.next=k);l.pending=k}}f.lanes|=c;k=f.alternate;null!==k&&(k.lanes|=c);df(f.return,c,b);h.lanes|=c;break}k=k.next}}else if(10===f.tag)g=f.type===b.type?null:f.child;else if(18===
f.tag){g=f.return;if(null===g)throw Error(m(341));g.lanes|=c;h=g.alternate;null!==h&&(h.lanes|=c);df(g,c,b);g=f.sibling}else g=f.child;if(null!==g)g.return=f;else for(g=f;null!==g;){if(g===b){g=null;break}f=g.sibling;if(null!==f){f.return=g.return;g=f;break}g=g.return}f=g}aa(a,b,e.children,c);b=b.child}return b;case 9:return e=b.type,d=b.pendingProps.children,Sb(b,c),e=qa(e),d=d(e),b.flags|=1,aa(a,b,d,c),b.child;case 14:return d=b.type,e=ya(d,b.pendingProps),e=ya(d.type,e),ni(a,b,d,e,c);case 15:return oi(a,
b,b.type,b.pendingProps,c);case 17:return d=b.type,e=b.pendingProps,e=b.elementType===d?e:ya(d,e),Fd(a,b),b.tag=1,ea(d)?(a=!0,ld(b)):a=!1,Sb(b,c),ei(b,d,e),uf(b,d,e,c),Af(null,b,d,!0,a,c);case 19:return wi(a,b,c);case 22:return pi(a,b,c)}throw Error(m(156,b.tag));};var pa=function(a,b,c,d){return new Tk(a,b,c,d)},aj="function"===typeof reportError?reportError:function(a){console.error(a)};Ud.prototype.render=Xf.prototype.render=function(a){var b=this._internalRoot;if(null===b)throw Error(m(409));
Sd(a,b,null,null)};Ud.prototype.unmount=Xf.prototype.unmount=function(){var a=this._internalRoot;if(null!==a){this._internalRoot=null;var b=a.containerInfo;yb(function(){Sd(null,a,null,null)});b[Ja]=null}};Ud.prototype.unstable_scheduleHydration=function(a){if(a){var b=nl();a={blockedOn:null,target:a,priority:b};for(var c=0;c<Ya.length&&0!==b&&b<Ya[c].priority;c++);Ya.splice(c,0,a);0===c&&Hg(a)}};var Cj=function(a){switch(a.tag){case 3:var b=a.stateNode;if(b.current.memoizedState.isDehydrated){var c=
hc(b.pendingLanes);0!==c&&(xe(b,c|1),ia(b,P()),0===(p&6)&&(Hc(),db()))}break;case 13:yb(function(){var b=Oa(a,1);if(null!==b){var c=Z();xa(b,a,1,c)}}),Wf(a,1)}};var Gg=function(a){if(13===a.tag){var b=Oa(a,134217728);if(null!==b){var c=Z();xa(b,a,134217728,c)}Wf(a,134217728)}};var xj=function(a){if(13===a.tag){var b=hb(a),c=Oa(a,b);if(null!==c){var d=Z();xa(c,a,b,d)}Wf(a,b)}};var nl=function(){return z};var wj=function(a,b){var c=z;try{return z=a,b()}finally{z=c}};se=function(a,b,c){switch(b){case "input":le(a,
c);b=c.name;if("radio"===c.type&&null!=b){for(c=a;c.parentNode;)c=c.parentNode;c=c.querySelectorAll("input[name="+JSON.stringify(""+b)+'][type="radio"]');for(b=0;b<c.length;b++){var d=c[b];if(d!==a&&d.form===a.form){var e=Rc(d);if(!e)throw Error(m(90));jg(d);le(d,e)}}}break;case "textarea":og(a,c);break;case "select":b=c.value,null!=b&&Db(a,!!c.multiple,b,!1)}};(function(a,b,c){xg=a;yg=c})(Tf,function(a,b,c,d,e){var f=z,g=ca.transition;try{return ca.transition=null,z=1,a(b,c,d,e)}finally{z=f,ca.transition=
g,0===p&&Hc()}},yb);var ol={usingClientEntryPoint:!1,Events:[ec,Ib,Rc,ug,vg,Tf]};(function(a){a={bundleType:a.bundleType,version:a.version,rendererPackageName:a.rendererPackageName,rendererConfig:a.rendererConfig,overrideHookState:null,overrideHookStateDeletePath:null,overrideHookStateRenamePath:null,overrideProps:null,overridePropsDeletePath:null,overridePropsRenamePath:null,setErrorHandler:null,setSuspenseHandler:null,scheduleUpdate:null,currentDispatcherRef:Sa.ReactCurrentDispatcher,findHostInstanceByFiber:Xk,
findFiberByHostInstance:a.findFiberByHostInstance||Yk,findHostInstancesForRefresh:null,scheduleRefresh:null,scheduleRoot:null,setRefreshHandler:null,getCurrentFiber:null,reconcilerVersion:"18.3.1"};if("undefined"===typeof __REACT_DEVTOOLS_GLOBAL_HOOK__)a=!1;else{var b=__REACT_DEVTOOLS_GLOBAL_HOOK__;if(b.isDisabled||!b.supportsFiber)a=!0;else{try{Uc=b.inject(a),Ca=b}catch(c){}a=b.checkDCE?!0:!1}}return a})({findFiberByHostInstance:ob,bundleType:0,version:"18.3.1-next-f1338f8080-20240426",
rendererPackageName:"react-dom"});Q.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED=ol;Q.createPortal=function(a,b){var c=2<arguments.length&&void 0!==arguments[2]?arguments[2]:null;if(!Yf(b))throw Error(m(200));return Wk(a,b,null,c)};Q.createRoot=function(a,b){if(!Yf(a))throw Error(m(299));var c=!1,d="",e=aj;null!==b&&void 0!==b&&(!0===b.unstable_strictMode&&(c=!0),void 0!==b.identifierPrefix&&(d=b.identifierPrefix),void 0!==b.onRecoverableError&&(e=b.onRecoverableError));b=Vf(a,1,!1,null,null,
c,!1,d,e);a[Ja]=b.current;sc(8===a.nodeType?a.parentNode:a);return new Xf(b)};Q.findDOMNode=function(a){if(null==a)return null;if(1===a.nodeType)return a;var b=a._reactInternals;if(void 0===b){if("function"===typeof a.render)throw Error(m(188));a=Object.keys(a).join(",");throw Error(m(268,a));}a=Bg(b);a=null===a?null:a.stateNode;return a};Q.flushSync=function(a){return yb(a)};Q.hydrate=function(a,b,c){if(!Vd(b))throw Error(m(200));return Wd(null,a,b,!0,c)};Q.hydrateRoot=function(a,b,c){if(!Yf(a))throw Error(m(405));
var d=null!=c&&c.hydratedSources||null,e=!1,f="",g=aj;null!==c&&void 0!==c&&(!0===c.unstable_strictMode&&(e=!0),void 0!==c.identifierPrefix&&(f=c.identifierPrefix),void 0!==c.onRecoverableError&&(g=c.onRecoverableError));b=Wi(b,null,a,1,null!=c?c:null,e,!1,f,g);a[Ja]=b.current;sc(a);if(d)for(a=0;a<d.length;a++)c=d[a],e=c._getVersion,e=e(c._source),null==b.mutableSourceEagerHydrationData?b.mutableSourceEagerHydrationData=[c,e]:b.mutableSourceEagerHydrationData.push(c,e);return new Ud(b)};Q.render=
function(a,b,c){if(!Vd(b))throw Error(m(200));return Wd(null,a,b,!1,c)};Q.unmountComponentAtNode=function(a){if(!Vd(a))throw Error(m(40));return a._reactRootContainer?(yb(function(){Wd(null,null,a,!1,function(){a._reactRootContainer=null;a[Ja]=null})}),!0):!1};Q.unstable_batchedUpdates=Tf;Q.unstable_renderSubtreeIntoContainer=function(a,b,c,d){if(!Vd(c))throw Error(m(200));if(null==a||void 0===a._reactInternals)throw Error(m(38));return Wd(a,b,c,!1,d)};Q.version="18.3.1-next-f1338f8080-20240426"});
})();

;(function(){
"use strict";
const { useState: state, useEffect: effect, useMemo: memo, useRef: ref, useContext, createContext, } = React;
const Context = createContext(null);
const ui = () => useContext(Context);
const symbols = {
    chat: 'M5 4h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9l-5 3v-4a2 2 0 0 1-1-2V6a2 2 0 0 1 2-2z M8 9h8M8 13h5',
    openThread: 'M6 18 18 6M7 6h11v11',
    home: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
    graph: 'M5 9v6a4 4 0 0 0 4 4h6M9 5h6M5 9a3 3 0 1 0 0-6 3 3 0 0 0 0 6M18 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6 M18 22a3 3 0 1 0 0-6 3 3 0 0 0 0 6',
    run: 'M2 12h5l3-9 4 18 3-9h5',
    clock: 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2',
    inbox: 'M3 13l4-9h10l4 9v7H3zM3 13h5l2 3h4l2-3h5',
    work: 'M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5',
    asset: 'M3 6c0-5 18-5 18 0s-18 5-18 0v12c0 5 18 5 18 0V6M3 12c0 5 18 5 18 0',
    report: 'M5 3h10l4 4v14H5zM14 3v5h5M9 16h6m-6-4h4',
    tune: 'M3 5h5m4 0h9M3 12h12m4 0h2M3 19h2m4 0h12M8 3h4v4H8zm7 7h4v4h-4zM5 17h4v4H5z',
    plus: 'M12 4v16M4 12h16',
    down: 'M6 9l6 6 6-6',
    right: 'M9 6l6 6-6 6',
    up: 'M6 15l6-6 6 6',
    arrow: 'M4 12h16m-6-6 6 6-6 6',
    back: 'M20 12H4m6-6-6 6 6 6',
    search: 'M17.5 10.5a7 7 0 1 1-14 0 7 7 0 1 1 14 0M16 16l5 5',
    close: 'M6 6l12 12M6 18L18 6',
    check: 'M4 12l5 5L20 6',
    pause: 'M7 5v14m10-14v14',
    stop: 'M6 6h12v12H6z',
    play: 'M6 4v16l14-8z',
    copy: 'M9 9h12v12H9zM5 15H3V3h12v2',
    download: 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
    info: 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 11v5m0-9v.3',
    folder: 'M3 6h7l2 3h9v11H3zM3 6V4h7l2 2h7v3',
    link: 'M10 13a5 5 0 0 0 7 .5l3-3a5 5 0 0 0-7-7l-2 2M14 11a5 5 0 0 0-7-.5l-3 3a5 5 0 0 0 7 7l2-2',
    terminal: 'M3 4h18v16H3zM7 9l3 3-3 3m6 0h4',
    moon: 'M21 14a9 9 0 1 1-11-11 8 8 0 0 0 11 11',
    chip: 'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3M9 19v3m6-3v3',
    layers: 'M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
    menu: 'M4 6h16M4 12h16M4 18h16',
    edit: 'M3 21l1-5L17 3l4 4L8 20zM14 6l4 4',
    reload: 'M20 9a8 8 0 1 0 0 6M21 4v6h-6',
    dot: 'M12 12h.01',
    bulb: 'M9 17c0-3-4-4-4-8a7 7 0 0 1 14 0c0 4-4 5-4 8ZM10 21h4',
    bars: 'M4 20V9m6 11V4m6 16v-6m5 6H2',
    shield: 'M12 2l8 3v6c0 5-3 8-8 11-5-3-8-6-8-11V5zM8 11l3 3 5-5',
};
function Icon({ name, size = 17 }) {
    return (React.createElement("svg", { width: size, height: size, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "1.75", strokeLinecap: "round", strokeLinejoin: "round", "aria-hidden": "true" },
        React.createElement("path", { d: symbols[name] || symbols.info })));
}
function Logo() {
    return (React.createElement("svg", { viewBox: "0 0 40 40", width: "34", height: "34", "aria-hidden": "true" },
        React.createElement("rect", { x: "1", y: "1", width: "38", height: "38", rx: "11", fill: "#087465" }),
        React.createElement("path", { d: "M10 26 21 9m-7 22 11-17m-3 16 8-12", stroke: "#c1f6dc", strokeWidth: "3.5", strokeLinecap: "round" }),
        React.createElement("circle", { cx: "29", cy: "29", r: "2.5", fill: "white" })));
}
const words = {
    reconstruction: '重建验收',
    'reconstruction.prepared': '分配重建输出目录',
    'reconstruction.ready': '重建结果已核验',
    'reconstruction.failed': '重建或文件登记失败',
    'reconstruction.approved': '本人确认重建可用',
    'reconstruction.completed': '重建验收完成',
    'reconstruction.blocked': '清理已停止',
    'reconstruction.preserved': '保留异常版本',
    notify: '唤起主会话',
    sent: '已送达',
    closed: '已结束',
    credit: '追加额度',
    probe_limit: '调整测算额度',
    'probe.limit_changed': '测算额度已调整',
    link: '关联主会话',
    batch: '限定批次',
    control: '交互运行',
    policy: '资源策略',
    activation: '恢复想法',
    local_import: '本地文件导入',
    'local.imported': '本地快照已就绪',
    'local.import_failed': '快照导入失败',
    't3.queued': '登记 T3 待审',
    't3.delivery': '同步 T3 待审',
    't3.refused': '拒绝不匹配的回复',
    't3.wake.queued': '登记唤起事件',
    't3.wake.receipt': '主会话回执',
    't3.wake.blocked': '模型派发受限',
    'probe.reserved': '预占测算额度',
    'probe.closed': '结算测算额度',
    'decision.expired': '申请到期',
    draft: '草稿',
    active: '已激活',
    shelved: '已搁置',
    archived: '已归档',
    pending: '待审批',
    authorized: '自主验证',
    continuation: '有限续训',
    direction: '方向变更',
    space_wait: '等待空间',
    approved: '已批准',
    rejected: '已驳回',
    answered: '已回答',
    queued: '等待资源',
    leased: '准备启动',
    running: '运行中',
    succeeded: '运行成功',
    failed: '失败',
    cancelled: '已取消',
    unknown: '待核实',
    waiting: '等待决策',
    revoked: '已撤销',
    stopping: '停止中',
    ended: '已结束',
    planned: '待集成',
    conflict: '存在冲突',
    runnable: '可运行',
    unverified: '未验证',
    verified: '已验证',
    stable: '稳定',
    deprecated: '已弃用',
    none: '无原版',
    not_started: '未开始',
    skipped: '已跳过',
    prepared: '已准备',
    completed: '已完成',
    blocked: '受阻',
    idea: '新想法',
    inherit: '继承审批',
    scope: '范围变更',
    round: '实验轮次',
    next_round: '下一轮实验',
    high_gpu: '高消耗训练',
    question: '研究问题',
    code: '代码',
    theory: '理论',
    experiment: '实验',
    failures: '失败经验',
    summary: '对话摘要',
    references: '文献与笔记',
    weights: '权重',
    environment: '环境',
    split: '数据划分',
    algorithm: '算法',
    parameters: '参数',
    evaluation: '评价',
    plot: '绘图脚本',
    data: '数据',
    other: '其他',
    global: '全局',
    project: '项目',
    task: '任务',
    main: '主 Agent',
    child: '子 Agent',
    grandchild: '孙 Agent',
    manager: '科研总管',
    memory: '记忆管理员',
    review: '独立评审',
    edge: '边缘保留曲率',
    curve: '离散曲率',
    spike: '尖峰校正',
    chroma: '纹理去噪',
    balance: '色偏校正',
    joint: '深度引导平滑',
    'demo.evidence': '引用合成回归证据',
    'project.created': '建立项目',
    'idea.proposed': '登记研究想法',
    'idea.updated': '更新想法',
    'variant.created': '派生独立方案',
    'decision.opened': '新增待处理事项',
    'decision.closed': '完成审批',
    'question.answered': '答复问题',
    'experiment.finished': '实验结束',
    'experiment.enqueued': '加入实验队列',
    'experiment.started': '开始实验',
    'work.verified': '工程验证结束',
    'work.planned': '保存组合清单',
    'checkpoint.change': '保存代码版本',
    'checkpoint.pre_run': '锁定实验输入',
    'checkpoint.finish': '归档运行现场',
    'checkpoint.pre_merge': '冻结集成清单',
    'checkpoint.post_merge': '保存集成版本',
    'demo.prepared': '样例就绪',
    'report.created': '生成事实报告',
    'round.proposed': '提交实验轮次',
    'policy.changed': '更新运行参数',
    'session.linked': '关联主会话',
    'desktop.reserved': '准备 T3 会话',
    'batch.started': '启动授权批次',
    'batch.finished': '批次结束',
    'task.waiting': '等待资源',
    'control.granted': '开启交互授权',
    'control.ended': '结束交互授权',
    'memory.appended': '追加研究记忆',
    'control.pause': '暂停派发',
    'control.resume': '恢复项目',
    'control.project': '停止项目',
    'grant.issued': '签发会话授权',
    'asset.created': '登记资产',
    'worker.spawned': '执行器已登记',
    'experiment.leased': '分配执行器',
    'session.message': '新增交接消息',
};
const label = (s) => words[s] || s;
const short = (s) => (s ? (s.includes('_') ? s.slice(-9) : s.slice(0, 9)) : '—');
const date = (d, full = false) => d
    ? new Date(typeof d === 'number' ? d * 1000 : d).toLocaleString('zh-CN', {
        ...(full ? { year: 'numeric' } : {}),
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        hour12: false,
    })
    : '—';
const fmt = (data) => JSON.stringify(data, null, 2);
const active = (t) => ['running', 'leased', 'unknown'].includes(t.status);
const pending = (d) => d.status === 'pending';
const named = (arr, id) => arr?.find((x) => x.id === id);
function lookup(arr, id) {
    return named(arr, id)?.name || short(id);
}
function Tag({ s, children, tone = '' }) {
    let cls = tone ||
        (['succeeded', 'runnable', 'verified', 'active', 'approved', 'completed', 'stable'].includes(s)
            ? 'green'
            : ['pending', 'waiting', 'unknown', 'stopping', 'queued', 'blocked', 'conflict'].includes(s)
                ? 'amber'
                : ['failed', 'rejected', 'revoked'].includes(s)
                    ? 'red'
                    : ['running', 'leased'].includes(s)
                        ? 'blue'
                        : 'slate');
    return React.createElement("span", { className: 'tag ' + cls }, children || label(s));
}
function B({ icon, children, tone = '', type = 'button', ...props }) {
    return (React.createElement("button", { className: 'button ' + tone, type: type, ...props },
        icon && React.createElement(Icon, { name: icon, size: 16 }),
        children));
}
function Tool({ icon, title, onClick, disabled = false }) {
    return (React.createElement("button", { type: "button", className: "tool", "aria-label": title, title: title, onClick: onClick, disabled: disabled },
        React.createElement(Icon, { name: icon })));
}
function Head({ title, sub, children }) {
    return (React.createElement("div", { className: "pagehead" },
        React.createElement("div", null,
            React.createElement("h1", null, title),
            sub && React.createElement("p", null, sub)),
        React.createElement("div", { className: "actions" }, children)));
}
function Panel({ title, children, action, sub, kind = '' }) {
    return (React.createElement("section", { className: 'panel ' + kind },
        title && (React.createElement("div", { className: "panelhead" },
            React.createElement("div", null,
                React.createElement("h2", null, title),
                sub && React.createElement("p", null, sub)),
            action)),
        children));
}
function Empty({ icon = 'folder', title, sub, children }) {
    return (React.createElement("div", { className: "empty" },
        React.createElement("span", null,
            React.createElement(Icon, { name: icon, size: 23 })),
        React.createElement("h3", null, title),
        sub && React.createElement("p", null, sub),
        children));
}
function Note({ tone = '', children }) {
    return (React.createElement("div", { className: 'note ' + tone },
        React.createElement(Icon, { name: "info" }),
        React.createElement("div", null, children)));
}
function Field({ title, hint, children }) {
    return (React.createElement("label", { className: "field" },
        React.createElement("span", null, title),
        children,
        hint && React.createElement("small", null, hint)));
}
function FieldInput({ title, value, set, area = 0, hint, required = false, ...rest }) {
    const T = area ? 'textarea' : 'input';
    return (React.createElement(Field, { title: title, hint: hint },
        React.createElement(T, { value: value ?? '', rows: area || undefined, onChange: (e) => set(e.target.value), required: required, ...rest })));
}
function Num({ title, value, set, hint, min = 0, max = 100000, step = 1 }) {
    return (React.createElement(FieldInput, { title: title, type: "number", value: value, set: (v) => set(v === '' ? null : +v), min: min, max: max, step: step, hint: hint }));
}
function Select({ title, value, set, options, hint, disabled = false }) {
    const control = (React.createElement("select", { disabled: disabled, value: value || '', onChange: (e) => set(e.target.value), "aria-label": title || '选择' }, options.map((o) => Array.isArray(o) ? (React.createElement("option", { value: o[0], key: o[0] }, o[1])) : (React.createElement("option", { value: o, key: o }, label(o))))));
    return title ? (React.createElement(Field, { title: title, hint: hint }, control)) : (control);
}
function Check({ value, set, children, disabled = false }) {
    return (React.createElement("label", { className: "check" },
        React.createElement("input", { type: "checkbox", checked: !!value, disabled: disabled, onChange: (e) => set(e.target.checked) }),
        children));
}
function useForm(initial) {
    const [form, set] = state(initial);
    return [
        form,
        (key, v) => set((old) => ({ ...old, [key]: v })),
        (key) => ({ value: form[key], set: (v) => set((old) => ({ ...old, [key]: v })) }),
    ];
}
function Code({ data, rows = false }) {
    return React.createElement("pre", { className: rows ? 'compact' : '' }, typeof data === 'string' ? data : fmt(data));
}
function Pair({ k, v }) {
    return (React.createElement("div", { className: "pair" },
        React.createElement("span", null, k),
        React.createElement("div", null, v ?? '未知')));
}
function Section({ children }) {
    return React.createElement("div", { className: "section" }, children);
}
function Data({ title = '详细信息', data, open = false }) {
    return (React.createElement("details", { open: open },
        React.createElement("summary", null, title),
        React.createElement(Code, { data: data })));
}
function Switch({ value, set, items }) {
    return (React.createElement("div", { className: "switch" }, items.map(([id, title]) => (React.createElement("button", { type: "button", key: id, onClick: () => set(id), className: value === id ? 'selected' : '' }, title)))));
}
function Dialog({ title, sub, wide = false, children, actions }) {
    const { close, busy, error } = ui(), node = ref(null);
    effect(() => {
        const el = node.current;
        el.showModal();
        return () => el.close();
    }, []);
    return (React.createElement("dialog", { ref: node, className: wide ? 'wide' : '', onCancel: (e) => {
            e.preventDefault();
            if (!busy)
                close();
        }, onClick: (e) => {
            if (e.target === node.current && !busy) {
                let b = node.current.getBoundingClientRect();
                if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom)
                    close();
            }
        } },
        React.createElement("div", { className: "dhead" },
            React.createElement("div", null,
                React.createElement("h2", null, title),
                sub && React.createElement("p", null, sub)),
            React.createElement(Tool, { icon: "close", title: "\u5173\u95ED", onClick: close, disabled: busy })),
        React.createElement("div", { className: "dbody" }, children),
        error && (React.createElement("div", { className: "derror", role: "alert" }, error)),
        React.createElement("div", { className: "dfoot" },
            React.createElement(B, { onClick: close, disabled: busy }, actions ? '取消' : '关闭'),
            actions)));
}
function Submit({ children, disabled = false, onClick, tone = 'primary', icon }) {
    const { busy, run } = ui();
    return (React.createElement(B, { icon: icon, tone: tone, disabled: busy || disabled, onClick: () => run(onClick) }, busy ? '处理中…' : children));
}
function Copy({ text }) {
    const { notify } = ui();
    return (React.createElement(B, { icon: "copy", onClick: async () => {
            try {
                await navigator.clipboard.writeText(text);
                notify('已复制到剪贴板');
            }
            catch {
                notify('请选中文字复制');
            }
        } }, "\u590D\u5236"));
}
function Confirm({ title, sub, action, button = '确认', danger = false }) {
    return (React.createElement(Dialog, { title: title, actions: React.createElement(Submit, { tone: danger ? 'danger' : 'primary', onClick: action }, button) },
        React.createElement("div", { className: "prose" }, sub)));
}
function Detail({ title, data }) {
    return (React.createElement(Dialog, { title: title, wide: true, actions: React.createElement(Copy, { text: typeof data === 'string' ? data : fmt(data) }) },
        React.createElement(Code, { data: data })));
}
function exportLink(pid, id) {
    return '/api/export?project=' + encodeURIComponent(pid) + '&id=' + encodeURIComponent(id);
}
async function request(path, body = null) {
    const res = await fetch(path, body
        ? {
            method: 'POST',
            headers: { 'X-RH-Local': '1', 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        }
        : { cache: 'no-store' });
    const payload = await res.json();
    if (!res.ok) {
        const e = new Error(payload.message || '操作异常');
        e.info = payload;
        e.status = res.status;
        throw e;
    }
    return payload;
}
const send = async (action, args = {}, project = null, request_id = crypto.randomUUID()) => (await request('/api/command', { action, args, project, request_id })).data;
const nav = [
    ['home', '项目总览'],
    ['graph', '演化图与想法'],
    ['run', '任务与实验'],
    ['inbox', '决策记录'],
    ['chip', '算力与调度'],
    ['work', '成果工程'],
    ['asset', '科研资产'],
    ['report', '批次与报告'],
    ['tune', '运行参数'],
];
function StatusLine({ value, label: txt, good }) {
    return (React.createElement("div", { className: "statusLine" },
        React.createElement("i", { className: 'led ' + (good ? 'ok' : '') }),
        txt,
        React.createElement("strong", null, value)));
}
function Stamp({ commit }) {
    return React.createElement("code", { title: commit }, short(commit));
}
function Groups({ items, set, values }) {
    return (React.createElement("div", { className: "checks" }, items.map(([id, name, disabled]) => (React.createElement(Check, { value: values.includes(id), disabled: !!disabled, key: id, set: (t) => set(t ? [...values, id] : values.filter((x) => x !== id)) }, name)))));
}
function DotCloud() {
    const lines = memo(() => Array.from({ length: 24 }, (_, j) => Array.from({ length: 38 }, (_, i) => {
        const u = i / 37 - 0.5, v = j / 23 - 0.5, h = 45 * Math.exp(-9 * ((u - 0.09) ** 2 + (v + 0.07) ** 2)) +
            17 * Math.sin(i / 6 + v * 5) -
            10 * Math.cos(6 * u);
        return [(u - v) * 196 + 220, (u + v) * 88 + 146 - h, h];
    })), []);
    return (React.createElement("svg", { className: "dotcloud", viewBox: "0 0 440 250", role: "img", "aria-label": "\u51E0\u4F55\u4E0E\u989C\u8272\u6837\u4F8B\u793A\u610F" },
        React.createElement("path", { fill: "none", stroke: "#98b9af", strokeDasharray: "4 4", d: "M24 150 220 55 416 150 220 245Z M220 245V142 M24 150V70M416 150V74" }),
        lines.map((row, j) => (React.createElement("g", { key: j }, row.map(([x, y, z], i) => (React.createElement("circle", { key: i, cx: x, cy: y, r: 1.75 + (j + 1) * 0.023, fill: z > 37 ? '#e4a452' : z > 20 ? '#308d79' : z > 5 ? '#579f99' : '#236f69', opacity: 0.4 + (0.6 * j) / 23 }))))))));
}
function T3Entry({ compact = false, renew = false }) {
    const { s, notify } = ui();
    const [loading, change] = state(false);
    const visit = async () => {
        const tab = window.open('about:blank', '_blank');
        if (!tab) {
            notify('请允许本机页面打开 T3 窗口');
            return;
        }
        tab.opener = null;
        const url = s.t3.url;
        const mark = 'research-approved-' + url;
        try {
            change(true);
            if (!url)
                throw Error('请先启动研序专用 T3 环境');
            if (!renew && localStorage.getItem(mark)) {
                tab.location.replace(url);
                return;
            }
            const result = await request('/api/t3/entry', {});
            const entry = new URL(result.entry);
            if (entry.origin !== new URL(url).origin || entry.pathname !== '/workflows')
                throw Error('配对地址与预期环境不同');
            tab.location.replace(result.entry);
            localStorage.setItem(mark, 'paired');
            notify('已打开 T3 · Needs you');
        }
        catch (err) {
            tab.close();
            notify(err.message);
        }
        finally {
            change(false);
        }
    };
    return (React.createElement(B, { tone: compact ? '' : 'primary', icon: "link", disabled: loading, onClick: visit, title: s.t3.reason, className: compact ? 'button yxEntry' : 'button ' + (renew ? '' : 'primary') }, loading ? '连接中…' : renew ? '重新配对网页' : compact ? 'T3 Code' : '打开 T3 待审'));
}
function desktopThread(s, idea) {
    const desktop = s.t3.desktop;
    if (!desktop)
        return {};
    const history = s.binding.filter((b) => (b.idea || null) === (idea?.id || null));
    const b = history.find((b) => b.active && b.mode === 't3');
    if (!b) {
        if (history.length)
            return { reason: '待重新关联' };
        if (s.decision.some((d) => d.type === 'link' && pending(d) && (d.idea || null) === (idea?.id || null)))
            return { reason: '关联待确认' };
        if (idea?.status === 'pending')
            return { reason: '提案待审' };
        if (idea &&
            (['archived', 'shelved'].includes(idea.status) ||
                (idea.status === 'draft' &&
                    (idea.origin !== 'human' || s.decision.some((d) => d.idea === idea.id && d.details?.new)))))
            return { reason: '激活后创建' };
        if (s.project.paused || s.project.stopped)
            return { reason: '项目已暂停' };
        return { reason: desktop.error ? '待同步' : '正在创建会话' };
    }
    if (desktop.missing.includes(b.thread) || (b.desktop && b.desktop.environment !== desktop.environment))
        return { reason: '请核对原会话' };
    const href = 't3code://threads/' + encodeURIComponent(desktop.environment) + '/' + encodeURIComponent(b.thread);
    return { href };
}
function DesktopLink({ idea = null, label = '在桌面 T3 对话' }) {
    const { s } = ui();
    const { href, reason } = desktopThread(s, idea);
    if (!s.t3.desktop)
        return null;
    return href ? (React.createElement("a", { className: "button soft yxOpen", href: href },
        React.createElement(Icon, { name: "chat", size: 16 }),
        label)) : (React.createElement("small", null, reason));
}
function DesktopConversations() {
    const { s, open } = ui();
    const desktop = s.t3.desktop;
    if (!desktop)
        return null;
    const items = s.idea.filter((i) => i.status !== 'archived');
    return (React.createElement(Panel, { kind: "yxConversations", title: "\u79D1\u7814\u5BF9\u8BDD", sub: "\u5728 T3 \u684C\u9762\u7AEF\u6253\u5F00\uFF0C\u521B\u5EFA\u4F1A\u8BDD\u4E0D\u4F1A\u53D1\u9001\u6D88\u606F\u6216\u542F\u52A8\u5B9E\u9A8C\u3002", action: React.createElement(DesktopLink, { label: "\u4E0E\u79D1\u7814\u603B\u7BA1\u5BF9\u8BDD" }) },
        desktop.error && React.createElement(Note, { tone: "warn" }, desktop.error),
        desktop.workspace && React.createElement("div", { className: "padded" },
            React.createElement("div", { className: "between" },
                React.createElement("b", null, "Windows \u9879\u76EE\u5DE5\u4F5C\u533A"),
                React.createElement(Copy, { text: desktop.workspace })),
            React.createElement(Code, { data: desktop.workspace }),
            React.createElement("small", null, "\u603B\u7BA1\u548C\u5404 Idea \u4F7F\u7528\u72EC\u7ACB\u5B50\u76EE\u5F55\u3002\u5DF2\u8FC1\u79FB\u4F1A\u8BDD\u7684\u6587\u5B57\u8BB0\u5F55\u5728\u5BF9\u5E94\u76EE\u5F55\u7684\u300C\u5386\u53F2\u5BF9\u8BDD.md\u300D\u3002")),
        !desktop.paired && React.createElement(Note, null, "\u5C1A\u672A\u6838\u5B9E\u684C\u9762\u5BA1\u6279\u8EAB\u4EFD\u3002\u53EF\u4F7F\u7528\u5DF2\u914D\u5BF9\u7684\u7F51\u9875\u6216\u624B\u673A\u5BA1\u6279\u3002"),
        items.length ? (React.createElement("div", { className: "yxThreads" }, items.map((i) => {
            const { href, reason } = desktopThread(s, i);
            const content = (React.createElement(React.Fragment, null,
                React.createElement("span", null,
                    React.createElement("small", null,
                        "Idea ",
                        String(i.number).padStart(2, '0'),
                        " \u00B7 ",
                        label(i.status)),
                    React.createElement("b", null, i.name)),
                React.createElement(Icon, { name: href ? 'openThread' : 'link', size: 17 })));
            return href ? (React.createElement("a", { key: i.id, href: href, title: '与主 Agent 对话 · ' + i.name, "aria-label": '在 T3 打开 ' + i.name }, content)) : (React.createElement("button", { key: i.id, onClick: () => open(React.createElement(Connect, { i: i })) },
                React.createElement("span", null,
                    React.createElement("small", null, reason),
                    React.createElement("b", null, i.name)),
                React.createElement(Icon, { name: "link", size: 17 })));
        }))) : (React.createElement("p", { className: "yxStart" }, "\u65B0\u5EFA\u60F3\u6CD5\u540E\uFF0C\u5BF9\u5E94\u7684\u4E3B Agent \u4F1A\u8BDD\u5C06\u51FA\u73B0\u5728\u8FD9\u91CC\u3002"))));
}
function ResearchBar() {
    const { s, go } = ui();
    const n = s.decision.filter(pending).length;
    const queued = s.delivery.filter((x) => x.status === 'queued').length;
    const sent = s.delivery.filter((x) => x.status === 'sent').length;
    return (React.createElement("section", { className: "yxBar" },
        React.createElement("span", { className: "yxIcon" },
            React.createElement(Icon, { name: "layers", size: 22 })),
        React.createElement("div", null,
            React.createElement("b", null, "\u7814\u5E8F \u00D7 T3 Code"),
            React.createElement("small", null, s.t3.online ? (s.t3.desktop?.paired ? '桌面端已配对' : '网页已连接') : s.t3.reason)),
        React.createElement("div", { className: "yxMeta" },
            React.createElement("b", null,
                sent,
                " \u9879\u5DF2\u9001\u8FBE",
                queued ? ' · ' + queued + ' 项等待同步' : ''),
            React.createElement("small", null, n ? '待审期间不启动相关实验' : '审批与答复统一保留在决策记录')),
        React.createElement(B, { icon: "chip", onClick: () => go('chip') }, "\u7B97\u529B\u660E\u7EC6"),
        React.createElement(T3Entry, null)));
}
const deliveryLabels = {
    queued: '等待投递',
    sent: '已送达 T3',
    closed: '已完成',
    failed: '需复查',
    expired: '已到期',
    superseded: '已重新投递',
    withdraw: '撤回中',
    blocked: '派发受限',
    unknown: '需核对',
    sending: '唤起中',
    delivered: '已回读',
    cancelled: '已取消',
};
function Inbox() {
    const { s, p, open } = ui();
    const [tab, swap] = state('pending');
    const [search, searchFor] = state('');
    const list = s.decision
        .slice()
        .reverse()
        .filter((d) => (tab === 'all' || (tab === 'pending') === pending(d)) &&
        [d.title, label(d.type), lookup(s.idea, d.idea), d.id].join(' ').includes(search.trim()));
    return (React.createElement(React.Fragment, null,
        React.createElement(Head, { title: "\u51B3\u7B56\u8BB0\u5F55", sub: s.mobile?.enabled
                ? '手机与电脑共用同一项决定。已在另一端处理的申请会自动撤回。'
                : '研究申请全天投递到 T3。未处理的申请会保留至到期。' },
            React.createElement(B, { icon: "plus", onClick: () => open(React.createElement(Ask, null)) }, "\u8BB0\u5F55\u95EE\u9898"),
            React.createElement(T3Entry, null)),
        React.createElement("div", { className: "yxLayout" },
            React.createElement("div", { className: "stack" },
                React.createElement("div", { className: "yxTabs" },
                    React.createElement(Switch, { value: tab, set: swap, items: [
                            ['pending', '待处理 ' + s.decision.filter(pending).length],
                            ['closed', '已处理'],
                            ['all', '全部'],
                        ] }),
                    React.createElement("input", { "aria-label": "\u7B5B\u9009\u8BB0\u5F55", value: search, onChange: (e) => searchFor(e.target.value), placeholder: "\u67E5\u627E\u60F3\u6CD5\u6216\u7533\u8BF7" })),
                React.createElement(Panel, { kind: "yxList" },
                    list.map((d) => {
                        const job = s.delivery.filter((x) => x.decision === d.id).at(-1);
                        return (React.createElement("button", { key: d.id, className: "yxDecision", onClick: () => open(React.createElement(Decide, { d: d })) },
                            React.createElement("div", null,
                                React.createElement("div", { className: "row" },
                                    React.createElement(Tag, { tone: pending(d) ? 'amber' : '' }, label(d.type)),
                                    React.createElement("small", null, date(d.created))),
                                React.createElement("h3", null, d.title),
                                React.createElement("small", null,
                                    d.idea ? lookup(s.idea, d.idea) : p.name,
                                    " \u00B7",
                                    ' ',
                                    pending(d) ? '截止 ' + date(d.expires) : label(d.status))),
                            React.createElement("span", null,
                                pending(d)
                                    ? deliveryLabels[job?.status] || '等待同步'
                                    : d.via === 't3-android'
                                        ? 'Android · T3'
                                        : d.via === 't3-desktop'
                                            ? 'T3 桌面端'
                                            : d.via === 't3-browser'
                                                ? 'T3 网页'
                                                : '本地历史',
                                ' ',
                                React.createElement(Icon, { name: "right", size: 16 }))));
                    }),
                    !list.length && (React.createElement(Empty, { icon: "check", title: "\u6CA1\u6709\u5339\u914D\u7684\u8BB0\u5F55", sub: "\u8C03\u6574\u7B5B\u9009\u6761\u4EF6\u6216\u67E5\u770B\u5168\u90E8\u8BB0\u5F55\u3002" })))),
            React.createElement("div", { className: "stack" },
                React.createElement(Panel, { title: s.t3.desktop ? 'T3 审批' : 'T3 网页端' },
                    React.createElement("div", { className: "padded detailStack" },
                        React.createElement(StatusLine, { label: "\u5BA1\u6279\u6295\u9012", value: s.t3.online ? '已连接' : '未连接', good: s.t3.online }),
                        React.createElement("p", null,
                            s.t3.desktop?.paired && (s.t3.native ? '在日常 Windows T3 打开「研序 · 科研中心」。' : '在桌面端选择「研序科研」环境。'),
                            "\u6253\u5F00 T3 \u7684\u547D\u4EE4\u9762\u677F\uFF0C\u9009\u62E9 ",
                            React.createElement("b", null, "Open workflows"),
                            "\uFF0C\u5728 ",
                            React.createElement("b", null, "Needs you"),
                            " \u96C6\u4E2D\u5904\u7406\u7533\u8BF7\u3002"),
                        React.createElement("p", null, "\u53EA\u6279\u51C6\u90E8\u5206\u5019\u9009\u65F6\uFF0C\u9009\u62E9\u6307\u5B9A\u7F16\u53F7\uFF0C\u5728\u7406\u7531\u6846\u586B\u5165 1,3 \u7B49\u7F16\u53F7\uFF0C\u7136\u540E\u6309 Ctrl + Enter\u3002"),
                        React.createElement(T3Entry, { renew: true }))),
                React.createElement(Panel, { title: "\u9879\u76EE\u603B\u7BA1", sub: s.binding.some((b) => b.role === 'manager' && b.active)
                        ? '已关联 · 默认只读'
                        : '汇总进度，修改想法需另行申请' },
                    React.createElement("div", { className: "padded actions" },
                        React.createElement(DesktopLink, null),
                        React.createElement(B, { icon: "link", onClick: () => open(React.createElement(Connect, null)) }, "\u7BA1\u7406\u603B\u7BA1\u5173\u8054")))))));
}
function Decide({ d }) {
    const { s } = ui();
    const item = named(s.decision, d.id) || d;
    const candidates = item.details.candidates || [];
    return (React.createElement(Dialog, { title: item.title, sub: label(item.type) + ' · ' + label(item.status), wide: true, actions: pending(item) && React.createElement(T3Entry, null) },
        pending(item) && React.createElement(Note, null, "\u5728\u5DF2\u914D\u5BF9\u7684 T3 \u5BA2\u6237\u7AEF\u6838\u5B9E\u672C\u6B21\u8303\u56F4\u5E76\u4F5C\u51FA\u51B3\u5B9A\u3002\u666E\u901A\u804A\u5929\u4E0D\u4F1A\u89E6\u53D1\u6388\u6743\u3002"),
        item.type === 'reconstruction' && React.createElement(ReconstructionScope, { request: item }),
        item.import_info && (React.createElement("div", { className: "source" },
            React.createElement(Pair, { k: "Windows \u6765\u6E90", v: item.details.source }),
            React.createElement(Pair, { k: "\u5BFC\u5165\u72B6\u6001", v: {
                    ready: item.import_info.path?.startsWith('ref:') ? '只读引用就绪' : '快照可读',
                    queued: '已批准，正在处理',
                    unavailable: '恢复后需重新导入',
                }[item.import_info.status] || label(item.import_info.status) }),
            React.createElement(Pair, { k: "\u7EB3\u5165\u8303\u56F4", v: item.details.included + ' 个文件 · ' + item.details.bytes + ' 字节' }),
            item.import_info.path && (React.createElement(Pair, { k: item.import_info.path.startsWith('ref:') ? '只读引用' : '本地快照', v: React.createElement("code", null, item.import_info.path) })),
            item.import_info.reason && React.createElement(Note, { tone: "warn" }, item.import_info.reason),
            item.import_info.files.length > 0 && (React.createElement(Data, { title: "\u5168\u90E8\u6587\u4EF6\u3001\u6821\u9A8C\u503C\u4E0E\u6392\u9664\u539F\u56E0", data: item.import_info.files, open: true })))),
        candidates.length > 0 && (React.createElement(React.Fragment, null,
            React.createElement(Pair, { k: "\u51BB\u7ED3\u7248\u672C", v: item.details.commit.slice(0, 12) }),
            item.details.input_refs && (React.createElement(Data, { title: "\u53EA\u8BFB\u5F15\u7528\u4E0E\u7248\u672C", data: item.details.input_refs, open: true })),
            item.details.output_files && (React.createElement(Pair, { k: "\u72EC\u7ACB\u8F93\u51FA\u6587\u4EF6", v: item.details.output_files.join('、') })),
            React.createElement(Pair, { k: "\u603B\u9884\u7B97", v: item.details.seconds_budget + ' 秒' }),
            candidates.map((v, n) => (React.createElement("div", { key: n, className: "yxCandidate" },
                React.createElement("b", null,
                    "#",
                    n + 1),
                React.createElement("code", null, Object.entries(v)
                    .map(([k, x]) => k + ' = ' + x)
                    .join(' · ') || '默认参数'),
                React.createElement(Tag, null, item.selected?.includes(n + 1) ? '已批准' : pending(item) ? '待确认' : '未授权')))))),
        item.note && React.createElement(Note, null, item.note),
        React.createElement(Data, { title: "\u5B8C\u6574\u7533\u8BF7", data: item.details, open: !candidates.length && item.type !== 'reconstruction' }),
        React.createElement(Data, { title: "\u6295\u9012\u8BB0\u5F55", data: s.delivery.filter((x) => x.decision === d.id) })));
}
function Connect({ i = null, v = null }) {
    const { p, s, act } = ui();
    const [thread, writeThread] = state('');
    const [wake, setWake, field] = useForm({ turns: 3, minutes: 15 });
    const binding = s.binding.find((x) => x.active && (x.idea || null) === (i?.id || null));
    const payload = { project: p.id, ...(i ? { idea: i.id, role: 'agent' } : { role: 'manager' }) };
    const instruction = '请用研序 MCP 工具 yanxu_attach 申请关联当前 T3 主会话，参数 ' +
        JSON.stringify(payload) +
        '。展示核对码，等我在 Needs you 确认后调用 yanxu_summary。';
    return (React.createElement(Dialog, { title: i ? '关联 Idea 主会话' : '关联项目总管', sub: i?.name || p.name, actions: React.createElement(T3Entry, null) },
        React.createElement(Note, null, i
            ? '一个 Idea 只保留一个当前主会话。换绑必须先确认，旧授权随之撤销。'
            : '总管可读项目概况、比较进度，修改任何 Idea 前先提交申请。'),
        binding && (React.createElement(React.Fragment, null,
            React.createElement(DesktopLink, { idea: i }),
            React.createElement(Pair, { k: "\u5F53\u524D\u4F1A\u8BDD", v: binding.thread }),
            React.createElement(Submit, { tone: "danger", onClick: () => act('session.unlink', { id: binding.id, revision: binding.revision }, '已解绑') }, "\u7ACB\u5373\u89E3\u7ED1"))),
        binding?.mode === 't3' && i && !s.autonomous && !s.t3.wake && (React.createElement(React.Fragment, null,
            React.createElement("h3", null, "\u4EA4\u4E92\u671F\u95F4\u81EA\u52A8\u5524\u8D77"),
            React.createElement(Note, { tone: "warn" }, "\u53EF\u80FD\u4EA7\u751F\u6A21\u578B\u8D39\u7528\u3002\u4EC5\u5728\u6B64\u770B\u677F\u7684\u4EA4\u4E92\u6388\u6743\u6709\u6548\u65F6\u5524\u8D77 T3 Supervised \u4E3B\u4F1A\u8BDD\u3002\u7ED3\u675F\u4EA4\u4E92\u4F1A\u64A4\u9500\u5269\u4F59\u5524\u8D77\u6B21\u6570\u3002"),
            React.createElement("div", { className: "form2" },
                React.createElement(Num, { title: "\u6700\u591A\u56DE\u5408", min: 1, max: 30, ...field('turns') }),
                React.createElement(Num, { title: "\u6709\u6548\u5206\u949F", min: 1, max: 60, ...field('minutes') })),
            binding.interactive_wake && (React.createElement(Pair, { k: "\u5269\u4F59\u56DE\u5408", v: binding.interactive_wake.turns + ' · 截止 ' + date(binding.interactive_wake.until) })),
            React.createElement(Submit, { disabled: !(s.my_control > s.now), onClick: () => act('review.request', { kind: 'notify', params: { id: binding.id, revision: binding.revision, ...wake } }, '已提交唤起申请') }, s.my_control > s.now ? '申请自动唤起' : '请先在总览申请交互运行'))),
        React.createElement("p", null,
            s.t3.native ? '需要换绑时，在 Windows 日常 T3 中打开目标会话。' : s.t3.desktop
                ? '需要换绑时，在 T3 的「研序科研」环境中打开目标会话。'
                : '在专用 T3 网页新建或打开目标会话。',
            "\u590D\u5236\u4EE5\u4E0B\u6307\u4EE4\uFF0C\u6838\u5BF9\u7533\u8BF7 ID \u548C\u914D\u5BF9\u7801\u540E\u518D\u6279\u51C6\u3002"),
        React.createElement(Code, { data: instruction }),
        React.createElement(Copy, { text: instruction }),
        React.createElement("p", null, "\u4E5F\u53EF\u4EE5\u76F4\u63A5\u7C98\u8D34\u79D1\u7814\u73AF\u5883\u4E2D\u7684\u4E3B\u4F1A\u8BDD\u94FE\u63A5\u6216 ID\u3002\u63D0\u4EA4\u540E\u8981\u5728 T3 \u6279\u51C6\u3002\u63A5\u624B\u524D\u5148\u6838\u5BF9\u4EA4\u63A5\u5305\u4E2D\u7684\u8FD0\u884C\u4EFB\u52A1\u3002"),
        React.createElement(FieldInput, { title: "\u5DF2\u6709 T3 \u4E3B\u4F1A\u8BDD", value: thread, set: writeThread, placeholder: "\u8F93\u5165\u4F1A\u8BDD ID \u6216\u7C98\u8D34\u94FE\u63A5" }),
        React.createElement(Submit, { disabled: !thread.trim(), onClick: () => act('review.request', {
                kind: 'link',
                params: {
                    ...payload,
                    thread: decodeURIComponent(thread.trim().split(/[?#]/)[0].split('/').filter(Boolean).at(-1)),
                },
            }, '已提交会话关联申请') }, "\u63D0\u4EA4\u5173\u8054\u7533\u8BF7")));
}
function durationYX(n) {
    if (!Number.isFinite(n))
        return '—';
    const h = Math.floor(n / 3600), m = Math.floor((n % 3600) / 60);
    return ((h ? h + ' 小时 ' : '') +
        (m ? m + ' 分 ' : '') +
        (n % 60 || (!h && !m) ? Math.round(n % 60) + ' 秒' : ''));
}
function MeasureForm({ idea, variant }) {
    const { p, act, call, run } = ui();
    const [f, set, b] = useForm({
        train_seconds: 240,
        steps: 100,
        steps_per_epoch: 100,
        epochs: 100,
        peak_mib: 8192,
        cards: 1,
        init_seconds: 0,
        eval_seconds: 0,
        save_seconds: 0,
    });
    const [estimate, show] = state(null);
    const same = estimate && estimate.key === JSON.stringify(f);
    return (React.createElement(Dialog, { title: "\u8BA1\u7B97\u8BAD\u7EC3\u9884\u7B97", sub: idea.name + ' · ' + variant.name, wide: true, actions: React.createElement(React.Fragment, null,
            React.createElement(Submit, { tone: "soft", onClick: async () => show({ key: JSON.stringify(f), ...(await call('probe.estimate', f)) }) }, "\u66F4\u65B0\u4F30\u7B97"),
            p.fixture && (React.createElement(Submit, { disabled: !same, onClick: () => act('probe.demo', { variant: variant.id, revision: variant.revision, sample: f }, '已记入独立演练账户') }, "\u767B\u8BB0\u6D4B\u7B97\u6F14\u7EC3"))) },
        React.createElement(Note, null, "\u624B\u5DE5\u8F93\u5165\u53EA\u4F9B\u9884\u7B97\u9884\u89C8\u3002\u5408\u6210\u6F14\u7EC3\u53EA\u6263\u6F14\u7EC3\u989D\u5EA6\uFF0C\u4E0D\u4F7F\u7528 GPU\uFF0C\u4E0D\u80FD\u636E\u6B64\u6279\u51C6\u771F\u5B9E\u8BAD\u7EC3\u3002"),
        React.createElement("div", { className: "yxGrid" }, [
            ['cards', '显卡数量'],
            ['peak_mib', '峰值显存 · MiB'],
            ['epochs', '计划 Epoch'],
            ['train_seconds', '测得训练秒数'],
            ['steps', '测量步数'],
            ['steps_per_epoch', '每个 Epoch 的步数'],
            ['init_seconds', '预热秒数'],
            ['eval_seconds', '每轮验证秒数'],
            ['save_seconds', '最终存盘秒数'],
        ].map(([key, txt]) => (React.createElement(Num, { key: key, title: txt, ...b(key), min: key.endsWith('_seconds') && key !== 'train_seconds' ? 0 : 1, step: key.endsWith('_seconds') ? 0.01 : 1 })))),
        same && (React.createElement("section", { className: "yxResult" },
            React.createElement("b", null,
                estimate.basis,
                !estimate.reliable ? ' · 样本不足，建议补测' : ''),
            React.createElement(Pair, { k: "\u6BCF\u4E2A Epoch", v: estimate.epoch_seconds + ' 秒' }),
            React.createElement(Pair, { k: "\u9884\u8BA1\u8017\u65F6", v: durationYX(estimate.wall_seconds) }),
            React.createElement(Pair, { k: "\u9884\u8BA1\u7B97\u529B", v: gpuHours(estimate.gpu_hours ?? estimate.gpu_seconds / 3600) + ' GPU 小时' }),
            React.createElement(Pair, { k: "\u5EFA\u8BAE\u9884\u7559\uFF08\u542B 15% \u4F59\u91CF\uFF09", v: durationYX(estimate.suggested_seconds) })))));
}
function gpuHours(hours) {
    return Number(hours.toFixed(6)).toString();
}
function ProbeLimitForm({ i, sim }) {
    const { act } = ui();
    const meter = sim ? i.sim_meter : i.meter;
    const [hours, setHours] = state(Number(gpuHours(meter.total)));
    const occupied = Math.round((meter.used + meter.reserved) * 3600);
    const value = hours === null ? -1 : Math.floor(hours * 3600 + 1e-9);
    const invalid = hours === null ||
        !Number.isFinite(hours) ||
        hours < 0 ||
        hours > 1000000 ||
        (value === 0 && hours > 0);
    const below = value < occupied;
    return (React.createElement(Dialog, { title: "\u8C03\u6574\u6D4B\u7B97\u989D\u5EA6", sub: i.name + (sim ? ' · 演练账户' : ' · 真实账户'), actions: React.createElement(Submit, { disabled: invalid || below || value === Math.round(meter.total * 3600), onClick: () => act('review.request', { kind: 'probe_limit', params: { idea: i.id, simulated: sim, hours, before: meter } }, '已提交到 T3，批准后更新总额度') }, "\u63D0\u4EA4 T3 \u5BA1\u6279") },
        React.createElement(Pair, { k: "\u5F53\u524D\u603B\u989D\u5EA6", v: gpuHours(meter.total) + ' GPU 小时' }),
        React.createElement(Num, { title: "\u65B0\u603B\u989D\u5EA6\uFF08GPU \u5C0F\u65F6\uFF09", value: hours, set: setHours, min: 0, max: 1000000, step: "any", hint: "\u53EF\u8F93\u5165\u5C0F\u6570\u3002\u65B0\u603B\u989D\u5305\u542B\u6B64\u524D\u8FFD\u52A0\u7684\u989D\u5EA6\uFF0C\u5DF2\u7528\u4E0E\u9884\u5360\u4E0D\u6E05\u96F6\u3002" }),
        React.createElement("div", { className: "actions" }, [0.5, 1, 2, 4].map((n) => (React.createElement(B, { key: n, onClick: () => setHours(n) }, n === 1 ? '默认 1 小时' : n + ' 小时')))),
        invalid ? (React.createElement(Note, { tone: "warn" }, "\u8BF7\u8F93\u5165\u6709\u6548\u7684\u975E\u8D1F\u5C0F\u65F6\u6570\u3002")) : below ? (React.createElement(Note, { tone: "warn" },
            "\u65B0\u603B\u989D\u5EA6\u4E0D\u80FD\u4F4E\u4E8E\u5DF2\u7528\u548C\u9884\u5360\u5408\u8BA1\u7684 ",
            gpuHours(occupied / 3600),
            " GPU \u5C0F\u65F6\u3002")) : (React.createElement(Pair, { k: "\u6279\u51C6\u540E\u53EF\u7528", v: gpuHours((value - occupied) / 3600) + ' GPU 小时' })),
        React.createElement(Note, null, "\u4EC5\u8C03\u6574\u6240\u9009 Idea \u7684\u6D4B\u7B97\u989D\u5EA6\uFF0C\u9700\u672C\u4EBA\u6279\u51C6\u3002\u4E0D\u4F1A\u542F\u52A8\u5B9E\u9A8C\u3002")));
}
function ExtendForm({ i, sim }) {
    const { act } = ui();
    const [f, set, b] = useForm({ hours: 0.5, reason: '' });
    return (React.createElement(Dialog, { title: "\u7533\u8BF7\u8FFD\u52A0\u6D4B\u7B97\u989D\u5EA6", sub: i.name + (sim ? ' · 演练账户' : ' · 真实账户'), actions: React.createElement(Submit, { disabled: !f.reason.trim() || !(f.hours >= 1 / 3600 && f.hours <= 24), onClick: () => act('probe.extend', { idea: i.id, simulated: sim, ...f }, '已提交到 T3') }, "\u63D0\u4EA4 T3 \u5BA1\u6279") },
        React.createElement(Num, { title: "\u8FFD\u52A0\u989D\u5EA6\uFF08GPU \u5C0F\u65F6\uFF09", min: 0, max: 24, step: "any", hint: "\u5728\u5F53\u524D\u603B\u989D\u4E0A\u589E\u52A0\uFF0C\u5355\u6B21\u6700\u591A\u8FFD\u52A0 24 GPU \u5C0F\u65F6\u3002", ...b('hours') }),
        React.createElement(FieldInput, { title: "\u6D4B\u7B97\u4F9D\u636E\u548C\u8FFD\u52A0\u539F\u56E0", area: 3, ...b('reason') })));
}
function StorageReadout({ disk }) {
    if (!disk || disk.unavailable)
        return React.createElement(Note, null, "\u6682\u65F6\u65E0\u6CD5\u6838\u5B9E\u78C1\u76D8\u5BB9\u91CF\uFF0C\u7B49\u5F85\u91CD\u65B0\u91C7\u6837\u3002");
    const gib = (bytes) => (bytes / 1073741824).toFixed(1) + ' GiB';
    return React.createElement(React.Fragment, null,
        React.createElement(Pair, { k: "\u6BCF\u4E2A Idea \u521D\u59CB\u8BA1\u5212", v: "100 GB \u00B7 \u6309\u9700\u8FFD\u52A0" }),
        React.createElement(Pair, { k: "\u9879\u76EE\u548C\u6D4B\u8BD5\u5171\u7528", v: disk.limit == null ? "按实际空间分配" : gib(disk.limit) }),
        disk.windows_drive && React.createElement(Pair, { k: disk.windows_drive + ' 所在盘空闲', v: gib(disk.windows_free) }),
        disk.wsl_free != null && React.createElement(Pair, { k: "WSL \u6587\u4EF6\u7CFB\u7EDF\u7A7A\u95F2", v: gib(disk.wsl_free) }),
        React.createElement(Pair, { k: "\u4FDD\u7559\u7A7A\u95F4", v: gib(disk.reserve) }),
        React.createElement(Pair, { k: "\u5F53\u524D\u53EF\u65B0\u589E", v: gib(disk.remaining) }),
        disk.wsl_free != null && React.createElement("small", null, "WSL \u4F4D\u4E8E Windows \u78C1\u76D8\u5185\uFF0C\u4E24\u5904\u7A7A\u95F2\u7A7A\u95F4\u4E0D\u80FD\u76F8\u52A0\u3002"));
}
function ResearchCompute() {
    const { p, s, open, go } = ui();
    const [id, pick] = state(''), [kind, toggle] = state('real');
    const [variant, choose] = state('');
    const i = named(s.idea, id) || s.idea[0];
    if (!i)
        return (React.createElement(Empty, { icon: "chip", title: "\u5C1A\u65E0\u53EF\u6D4B\u7B97\u7684\u60F3\u6CD5", sub: "\u9009\u62E9\u5DF2\u767B\u8BB0\u7684\u7814\u7A76\u65B9\u5411\u67E5\u770B\u7528\u91CF\u3002" },
            React.createElement(B, { onClick: () => go('graph') }, "\u67E5\u770B\u60F3\u6CD5")));
    const sim = p.fixture && kind === 'sim', meter = sim ? i.sim_meter : i.meter;
    if (meter?.unit !== 'GPU 小时')
        return React.createElement(Note, null, "\u6B63\u5728\u66F4\u65B0\u6D4B\u7B97\u989D\u5EA6\uFF0C\u8BF7\u5728\u670D\u52A1\u91CD\u542F\u540E\u5237\u65B0\u770B\u677F\u3002");
    const records = s.probe.filter((x) => x.idea === i.id && x.simulated === sim).reverse();
    const jobs = s.wake.filter((x) => x.idea === i.id).reverse();
    const vars = s.variant.filter((v) => v.idea === i.id);
    const total = meter.total;
    const v = named(vars, variant) || vars[0];
    const latest = records.find((r) => r.estimate)?.estimate;
    const ratio = total > 0 ? Math.floor((meter.remaining / total) * 100 + 1e-9) : 0;
    const change = s.decision.find((d) => d.type === 'probe_limit' && d.idea === i.id && d.details.simulated === sim && pending(d));
    return (React.createElement(React.Fragment, null,
        React.createElement(Head, { title: "\u7B97\u529B\u4E0E\u8C03\u5EA6", sub: s.autonomous ? "每个 Idea 共 8 GPU 小时，训练、推理和评估共用。只在任务结束并确认释放后换卡。" : "每个 Idea 默认 1 GPU 小时。所有方案共享余额，换会话不会重置。" }, p.fixture && (React.createElement(Switch, { value: kind, set: toggle, items: [
                ['real', '真实账户'],
                ['sim', '合成演练'],
            ] }))),
        React.createElement("div", { className: "yxLayout" },
            React.createElement("div", { className: "stack" },
                React.createElement(Panel, { title: s.autonomous ? "本机验证累计额度" : "想法测算额度", action: !s.autonomous &&
                        React.createElement("div", { className: "actions" },
                            React.createElement(B, { icon: "tune", tone: "primary", onClick: () => open(React.createElement(ProbeLimitForm, { i: i, sim: sim })) }, "\u8C03\u6574\u989D\u5EA6"),
                            React.createElement(B, { icon: "plus", onClick: () => open(React.createElement(ExtendForm, { i: i, sim: sim })) }, "\u7533\u8BF7\u8FFD\u52A0")) },
                    React.createElement("div", { className: "padded detailStack" },
                        React.createElement(Select, { title: "\u7814\u7A76\u60F3\u6CD5", value: i.id, set: pick, options: s.idea.map((x) => [x.id, x.name]) }),
                        React.createElement("div", { className: 'yxBudget ' + (sim ? 'isDemo' : '') },
                            React.createElement("div", { className: "yxRing", style: { background: 'conic-gradient(var(--accent) ' + ratio + '%,#dce9e7 0)' } },
                                React.createElement("b", null,
                                    ratio,
                                    "%")),
                            React.createElement("div", null,
                                React.createElement("small", null,
                                    sim ? '演练余额' : '可用额度',
                                    " \u00B7 GPU \u5C0F\u65F6"),
                                React.createElement("h2", null,
                                    gpuHours(meter.remaining),
                                    " ",
                                    React.createElement("em", null,
                                        "/ ",
                                        gpuHours(total))),
                                React.createElement("small", null,
                                    "\u5DF2\u7528 ",
                                    gpuHours(meter.used),
                                    "\u3000\u9884\u5360 ",
                                    gpuHours(meter.reserved),
                                    "\u3000\u8FFD\u52A0",
                                    ' ',
                                    gpuHours(meter.added)))),
                        change && (React.createElement(Note, null,
                            "\u8C03\u6574\u81F3 ",
                            gpuHours(change.details.hours),
                            " GPU \u5C0F\u65F6\u7684\u7533\u8BF7\u5F85\u5BA1\u3002\u6279\u51C6\u524D\u6CBF\u7528\u5F53\u524D\u989D\u5EA6\u3002")),
                        v && (React.createElement(React.Fragment, null,
                            React.createElement(Select, { title: "\u4EE3\u7801\u65B9\u6848", value: v.id, set: choose, options: vars.map((x) => [x.id, x.name]) }),
                            React.createElement("div", { className: "actions" },
                                React.createElement(B, { tone: "primary", icon: "chip", onClick: () => open(React.createElement(MeasureForm, { idea: i, variant: v })) }, "\u8BA1\u7B97\u8BAD\u7EC3\u9884\u7B97"),
                                React.createElement(B, { onClick: () => open(React.createElement(Connect, { i: i, v: v })) }, "\u4E3B\u4F1A\u8BDD")))),
                        s.autonomous && React.createElement(React.Fragment, null,
                            React.createElement(StorageReadout, { disk: s.validation_policy.disk }),
                            React.createElement(Pair, { k: "API \u8D39\u7528", v: "\u4E0D\u9650\u65E5\u989D\u548C\u9636\u6BB5\u989D\u5EA6 \u00B7 \u65E0\u9700\u81EA\u52A8\u5BF9\u8D26" }),
                            React.createElement(Data, { title: "\u672C Idea \u5206\u9636\u6BB5\u8D39\u7528\u8BB0\u5F55", data: s.validation.filter(x => x.idea === i.id && x.category === 'cost') }),
                            React.createElement(Pair, { k: "\u7EED\u8BAD\u5DF2\u7528 / \u9884\u5360", v: gpuHours(meter.extension_used || 0) + " / " + gpuHours(meter.extension_reserved || 0) + " GPU 小时" }),
                            React.createElement(Pair, { k: "GPU \u7B49\u5F85", v: s.task.filter(t => t.idea === i.id && t.device === "gpu" && t.status === "queued").length + " 项" }),
                            React.createElement(Data, { title: "GPU \u6267\u884C\u4E0E\u7B49\u5F85\u8BB0\u5F55", data: s.gpu_job.filter(x => x.idea === i.id) })),
                        React.createElement(Note, null, sim
                            ? '演练使用手工测量样本，只用于核对计费和估算。'
                            : s.validation_policy?.gpu_live ? '排队不扣时。任务记录显示各自时长，同一 Idea 在同卡上的重叠时间仅扣一次。额度用尽后须核对续训证据。' : '当前环境未开通 GPU 执行。'))),
                React.createElement(Panel, { title: "\u6D4B\u7B97\u8BB0\u5F55", sub: sim ? '独立演练账户' : '仅显示监护进程确认的记录' }, records.length ? (records.map((x) => (React.createElement("button", { className: "yxDecision", key: x.id, onClick: () => open(React.createElement(Detail, { title: "\u5B8C\u6574\u6D4B\u7B97\u8BB0\u5F55", data: x })) },
                    React.createElement("div", null,
                        React.createElement("b", null, lookup(vars, x.variant)),
                        React.createElement("p", null,
                            date(x.created),
                            " \u00B7 ",
                            x.cards,
                            " \u5361 \u00B7 ",
                            x.estimate?.basis || x.status)),
                    React.createElement("span", null,
                        gpuHours(x.charged / 3600),
                        " GPU \u5C0F\u65F6 ",
                        React.createElement(Icon, { name: "right" })))))) : (React.createElement(Empty, { icon: "clock", title: "\u6682\u65E0\u6D4B\u7B97\u8BB0\u5F55", sub: p.fixture && !sim ? '可切换到合成演练查看模拟测算。' : '记录将按时间倒序显示。' })))),
            React.createElement("div", { className: "stack" },
                latest && (React.createElement(Panel, { title: "\u6700\u8FD1\u4E00\u6B21\u4F30\u7B97" },
                    React.createElement("div", { className: "padded" },
                        React.createElement(Pair, { k: "\u6BCF\u8F6E\u8BAD\u7EC3", v: durationYX(latest.epoch_seconds) }),
                        React.createElement(Pair, { k: "\u9884\u8BA1\u65F6\u957F", v: durationYX(latest.wall_seconds) }),
                        React.createElement(Pair, { k: "\u9884\u8BA1\u7B97\u529B", v: gpuHours(latest.gpu_hours ?? latest.gpu_seconds / 3600) + ' GPU 小时' }),
                        React.createElement(Pair, { k: "\u5CF0\u503C\u663E\u5B58", v: latest.peak_mib + ' MiB' })))),
                React.createElement(Panel, { title: "\u4E3B\u4F1A\u8BDD\u8C03\u5EA6", sub: s.t3.provider || '尚未连接 T3' }, jobs.length ? (jobs.map((x) => (React.createElement("div", { className: "yxDecision", key: x.id },
                    React.createElement("div", null,
                        React.createElement("b", null, {
                            diagnose: '错误诊断',
                            analyse: '分析结果',
                            decision: '决策回执',
                            handoff: '会话交接',
                        }[x.purpose]),
                        React.createElement("p", null, x.reason || date(x.created))),
                    React.createElement(Tag, null, deliveryLabels[x.status]))))) : (React.createElement(Empty, { icon: "terminal", title: "\u6682\u65E0\u5524\u8D77\u8BB0\u5F55", sub: "\u5173\u8054\u4E3B\u4F1A\u8BDD\u540E\uFF0C\u5B9E\u9A8C\u5B8C\u6210\u4E0E\u5F02\u5E38\u4F1A\u5728\u8FD9\u91CC\u7559\u4E0B\u8BB0\u5F55\u3002" }))),
                React.createElement(InfoGPU, null)))));
}
function PhoneIcon({ size = 17 }) {
    return (React.createElement("svg", { width: size, height: size, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "1.8", strokeLinecap: "round", "aria-hidden": "true" },
        React.createElement("rect", { x: "5.5", y: "2", width: "13", height: "20", rx: "3" }),
        React.createElement("path", { d: "M10 5h4M11 19h2" })));
}
function PhoneApproval() {
    const { s, busy, run, refresh } = ui();
    const [device, setDevice] = state(s.mobile);
    const [check, setCheck] = state(false);
    const [feedback, setFeedback] = state('');
    const [loading, setLoading] = state(true);
    const [issue, setIssue] = state('');
    const approved = device.enabled && device.paired && !device.needs_pair;
    const label = (device.device || 'Android') + (device.device_hint ? ' · ' + device.device_hint : '');
    const status = !device.available ? '暂不可用' : approved ? '审批已授权' : '未授权';
    const disabled = busy || loading;
    const canPair = device.available && device.connected && device.device_hint?.length === 8;
    effect(() => {
        let current = true;
        request('/api/mobile', { action: 'status' })
            .then(({ mobile }) => {
            if (current)
                setDevice(mobile);
        })
            .catch(() => {
            if (current)
                setIssue('未能核对设备状态。请检查本机 T3 连接，再重新检查。');
        })
            .finally(() => {
            if (current)
                setLoading(false);
        });
        return () => {
            current = false;
        };
    }, []);
    function perform(action) {
        return run(async () => {
            setCheck(false);
            setFeedback('');
            setIssue('');
            try {
                const result = await request('/api/mobile', action === 'pair' ? { action, device_hint: device.device_hint } : { action });
                setDevice(result.mobile);
                if (action === 'pair')
                    setFeedback('授权结果已更新，请核对设备和状态。');
                if (action === 'refresh')
                    setFeedback('已请求更新科研中心。请在手机会话中核对最新摘要。');
                if (action === 'revoke')
                    setFeedback('已撤销手机审批授权。T3 网页仍可处理待审事项。');
                refresh().catch(() => { });
            }
            catch (err) {
                setIssue('操作结果尚未核实，请重新检查设备状态。');
                throw err;
            }
        });
    }
    return (React.createElement(Dialog, { title: "\u624B\u673A\u5BA1\u6279", sub: "\u5728 Android \u7248 T3 Code \u67E5\u770B\u8FDB\u5EA6\u3001\u5904\u7406\u79D1\u7814\u7533\u8BF7" },
        React.createElement("div", { className: "yxPhone" },
            React.createElement("div", { className: "yxPhoneDevice" },
                React.createElement("span", null,
                    React.createElement(PhoneIcon, { size: 25 })),
                React.createElement("div", null,
                    React.createElement("strong", null, label),
                    React.createElement("small", null, loading
                        ? '正在检查设备…'
                        : issue
                            ? '状态待核实'
                            : device.connected
                                ? '手机在线'
                                : '手机未连接')),
                React.createElement(Tag, { tone: approved && !issue ? 'green' : 'amber' }, issue ? '待核对' : status)),
            React.createElement("div", { className: "yxPhoneGrid" },
                React.createElement("div", null,
                    React.createElement("small", null, "\u79D1\u7814\u4E2D\u5FC3"),
                    React.createElement("b", null, device.thread_ready ? '会话已就绪' : '等待同步')),
                React.createElement("div", null,
                    React.createElement("small", null, "\u5F85\u5BA1\u4E8B\u9879"),
                    React.createElement("b", null, Number.isInteger(device.pending) ? device.pending + ' 项' : '待同步')),
                React.createElement("div", null,
                    React.createElement("small", null, "\u6700\u8FD1\u540C\u6B65"),
                    React.createElement("b", null, device.last_sync ? date(device.last_sync) : '暂无记录'))),
            issue && React.createElement(Note, { tone: "warn" }, issue),
            device.reason && React.createElement("p", null, device.reason),
            typeof device.last_result === 'string' &&
                device.last_result &&
                device.last_result !== device.reason && React.createElement("p", null,
                "\u4E0A\u6B21\u7ED3\u679C \u00B7 ",
                device.last_result),
            React.createElement("ol", { className: "yxPhoneGuide" },
                React.createElement("li", null,
                    "\u5728 T3 \u624B\u673A App \u4E2D\u9009\u62E9\u8FD9\u53F0 Windows \u7535\u8111\uFF0C\u6253\u5F00\u9879\u76EE ",
                    React.createElement("b", null, "\u7814\u5E8F \u00B7 \u79D1\u7814\u4E2D\u5FC3"),
                    "\u3002"),
                React.createElement("li", null,
                    "\u8FDB\u5165 ",
                    React.createElement("b", null, "\u79D1\u7814\u5F85\u5BA1\u4E0E\u8FDB\u5EA6"),
                    "\uFF0C\u70B9\u51FB\u6458\u8981\u91CC\u7684\u7533\u8BF7\u94FE\u63A5\uFF0C\u6838\u5BF9\u5019\u9009\u3001\u7248\u672C\u548C\u9884\u7B97\u540E\u518D\u51B3\u5B9A\u3002\u53D1\u9001\u300C\u5237\u65B0\u300D\u53EF\u67E5\u770B\u6700\u65B0\u8FDB\u5EA6\u3002")),
            !device.connect_enabled && (React.createElement(Note, { tone: "warn" }, "T3 Connect \u5F53\u524D\u672A\u542F\u7528\uFF0C\u5173\u5C4F\u540E\u4E0D\u4FDD\u8BC1\u6536\u5230\u63A8\u9001\u3002\u53EF\u4E3B\u52A8\u6253\u5F00 App \u67E5\u770B\u3002")),
            !approved && !canPair && !loading && !issue && (React.createElement("p", null, "\u8BF7\u53EA\u4FDD\u7559\u4E00\u53F0\u9700\u8981\u6388\u6743\u7684 Android \u624B\u673A\u8FDE\u63A5\u5E76\u6253\u5F00 T3 App\uFF0C\u7136\u540E\u91CD\u65B0\u68C0\u67E5\u3002")),
            feedback && (React.createElement("p", { className: "yxPhoneFeedback", role: "status" }, feedback)),
            check ? (React.createElement("section", { className: "yxPhoneCheck" },
                React.createElement("b", null,
                    "\u786E\u8BA4\u5141\u8BB8 ",
                    label,
                    " \u5BA1\u6279\u79D1\u7814\u7533\u8BF7\uFF1F"),
                React.createElement("p", null, "\u8BF7\u6838\u5B9E\u5F53\u524D\u4EC5\u8FD9\u53F0\u624B\u673A\u5728\u7EBF\u3002\u6388\u6743\u540E\uFF0C\u624B\u673A\u7AEF\u7684\u51B3\u5B9A\u4F1A\u548C\u7F51\u9875\u7248\u5171\u7528\u540C\u4E00\u4EFD\u5BA1\u6279\u8BB0\u5F55\u3002"),
                React.createElement("div", { className: "actions" },
                    React.createElement(B, { disabled: disabled, onClick: () => setCheck(false) }, "\u8FD4\u56DE"),
                    React.createElement(B, { tone: "primary", disabled: disabled || !canPair || !!issue, onClick: () => perform('pair') }, "\u786E\u8BA4\u6388\u6743")))) : (React.createElement("div", { className: "actions" },
                React.createElement(B, { icon: "reload", disabled: disabled, onClick: () => perform('status') }, "\u91CD\u65B0\u68C0\u67E5"),
                approved ? (React.createElement(B, { tone: "primary", disabled: disabled || !!issue, onClick: () => perform('refresh') }, "\u66F4\u65B0\u79D1\u7814\u4E2D\u5FC3")) : (React.createElement(B, { tone: "primary", disabled: disabled || !canPair || !!issue, onClick: () => {
                        setCheck(true);
                        setFeedback('');
                    } }, "\u6388\u6743\u6B64\u624B\u673A")),
                (device.paired || device.enabled) && (React.createElement(B, { tone: "dangerSoft", disabled: disabled, onClick: () => perform('revoke') }, "\u64A4\u9500\u624B\u673A\u6388\u6743")))))));
}
function ProviderPresets() {
    const { busy, run } = ui();
    const [data, setData] = state(null);
    const [form, setForm] = state(null);
    const [issue, setIssue] = state('');
    const [message, setMessage] = state('');
    const [remove, setRemove] = state('');
    const api = '/api/t3/presets';
    effect(() => {
        let current = true;
        request(api, { action: 'list' })
            .then((value) => {
            if (current)
                setData(value);
        })
            .catch((e) => {
            if (current)
                setIssue(e.message);
        });
        return () => {
            current = false;
        };
    }, []);
    const original = data?.items.find((x) => x.id === form?.id);
    const changed = original && original.url !== form.url.trim().replace(/\/+$/, '');
    const editingActive = !!original && data.active === form.id;
    function edit(row) {
        setForm({ id: '', name: '', url: '', model: '', ...row, key: '' });
        setRemove('');
        setIssue('');
        setMessage('');
    }
    function commit(action, id, activate = false) {
        return run(async () => {
            setIssue('');
            setMessage(activate ? '正在切换，等待 Linux T3 重新连接…' : '');
            try {
                const updated = await request(api, {
                    ...(action === 'save' ? form : {}),
                    action,
                    id,
                    activate,
                    revision: data.revision,
                });
                setData(updated);
                setForm(null);
                setRemove('');
                setMessage(activate
                    ? '已切换，Linux T3 已重新连接。'
                    : action === 'delete'
                        ? '预设已删除。'
                        : '预设已保存。');
            }
            catch (e) {
                setMessage('');
                setIssue(e.message);
            }
        });
    }
    const valid = form &&
        form.name.trim() &&
        form.model.trim() &&
        form.url.trim() &&
        (form.key.trim() || (original && !changed));
    return (React.createElement(Dialog, { title: "\u4F9B\u5E94\u5546\u9884\u8BBE", sub: "\u7814\u5E8F\u79D1\u7814 \u00B7 Linux T3 \u00B7 Codex", wide: true },
        React.createElement("div", { className: "yxPresets" },
            issue && (React.createElement("div", { role: "alert" },
                React.createElement(Note, { tone: "warn" }, issue))),
            message && (React.createElement("div", { role: "status", className: "yxPresetMessage" }, message)),
            !data && !issue && React.createElement("p", null, "\u6B63\u5728\u8BFB\u53D6\u9884\u8BBE\u2026"),
            data && !form && (React.createElement(React.Fragment, null,
                React.createElement("div", { className: "yxPresetBar" },
                    React.createElement("strong", null,
                        "\u5DF2\u4FDD\u5B58\u7684\u8FDE\u63A5 \u00B7 ",
                        data.items.length),
                    React.createElement(B, { tone: "primary", icon: "plus", disabled: busy, onClick: () => edit() }, "\u65B0\u589E\u9884\u8BBE")),
                data.items.length === 0 && React.createElement("p", null, "\u6DFB\u52A0\u7B2C\u4E00\u4E2A\u652F\u6301 Responses API \u7684\u4F9B\u5E94\u5546\u3002"),
                data.items.map((x) => {
                    const active = x.id === data.active;
                    return (React.createElement("div", { key: x.id, className: 'yxPresetRow' + (active ? ' isActive' : '') },
                        React.createElement("div", null,
                            React.createElement("strong", null, x.name),
                            active && React.createElement("span", { className: "yxPresetBadge" }, "\u4F7F\u7528\u4E2D"),
                            React.createElement("p", null, x.model),
                            React.createElement("small", null, x.url)),
                        React.createElement("div", { className: "yxPresetActions" }, remove === x.id ? (React.createElement(React.Fragment, null,
                            React.createElement(B, { disabled: busy, onClick: () => setRemove('') }, "\u53D6\u6D88"),
                            React.createElement(B, { disabled: busy, tone: "danger", onClick: () => commit('delete', x.id) }, "\u786E\u8BA4\u5220\u9664"))) : (React.createElement(React.Fragment, null,
                            !active && (React.createElement(B, { disabled: busy, tone: "primary", onClick: () => commit('use', x.id, true) }, "\u5207\u6362")),
                            React.createElement(B, { disabled: busy, onClick: () => edit(x) }, "\u7F16\u8F91"),
                            !active && (React.createElement(B, { disabled: busy, tone: "dangerSoft", onClick: () => setRemove(x.id) }, "\u5220\u9664")))))));
                }),
                React.createElement("p", { className: "yxPresetHint" }, "\u5207\u6362\u4F1A\u77ED\u6682\u91CD\u542F Linux T3\uFF0C\u5F71\u54CD\u6B64\u73AF\u5883\u7684\u5168\u90E8\u9879\u76EE\u3002\u5DF2\u6709\u4F1A\u8BDD\u53EF\u80FD\u4FDD\u7559\u539F\u6A21\u578B\uFF0C\u8BF7\u5728 T3 \u6838\u5BF9\u3002\u540E\u7EED\u6D88\u606F\u548C\u4E0A\u4E0B\u6587\u5C06\u53D1\u9001\u7ED9\u9009\u4E2D\u7684\u4F9B\u5E94\u5546\u3002"))),
            form && (React.createElement(React.Fragment, null,
                React.createElement("div", { className: "yxPresetBar" },
                    React.createElement("strong", null, original ? '编辑预设' : '新增预设'),
                    React.createElement(B, { disabled: busy, icon: "back", onClick: () => {
                            setForm(null);
                            setIssue('');
                        } }, "\u8FD4\u56DE\u5217\u8868")),
                React.createElement(FieldInput, { title: "\u9884\u8BBE\u540D\u79F0", maxLength: 60, placeholder: "\u4F8B\u5982 \u5B9E\u9A8C\u5BA4\u7F51\u5173", disabled: busy, value: form.name, set: (name) => setForm({ ...form, name }) }),
                React.createElement(FieldInput, { title: "\u63A5\u53E3\u5730\u5740 \u00B7 Base URL", autoComplete: "off", placeholder: "https://api.openai.com/v1", hint: "\u4F7F\u7528\u517C\u5BB9 Responses API \u7684\u57FA\u7840\u5730\u5740\u3002\u8FDC\u7A0B\u4F7F\u7528 HTTPS\uFF0C\u672C\u673A\u53EF\u7528 HTTP\u3002", disabled: busy, value: form.url, set: (url) => setForm({ ...form, url }) }),
                React.createElement(FieldInput, { title: "\u9ED8\u8BA4\u6A21\u578B ID", autoComplete: "off", placeholder: "\u586B\u5199\u4F9B\u5E94\u5546\u63D0\u4F9B\u7684\u6A21\u578B ID", disabled: busy, value: form.model, set: (model) => setForm({ ...form, model }) }),
                React.createElement(FieldInput, { title: "API Key", autoComplete: "new-password", type: "password", spellCheck: false, placeholder: original && !changed ? '已保存，留空沿用现有密钥' : '输入 API Key', hint: "\u5BC6\u94A5\u4FDD\u5B58\u5728 WSL \u5F53\u524D\u7528\u6237\u7684\u79C1\u6709\u6587\u4EF6\u4E2D\uFF0C\u7F51\u9875\u4E0D\u56DE\u663E\u5DF2\u4FDD\u5B58\u7684\u5BC6\u94A5\u3002", disabled: busy, value: form.key, set: (key) => setForm({ ...form, key }) }),
                changed && React.createElement(Note, { tone: "warn" }, "\u66F4\u6362\u5730\u5740\u987B\u91CD\u65B0\u8F93\u5165\u5BC6\u94A5\uFF0C\u539F\u5730\u5740\u7684\u9644\u52A0\u8BF7\u6C42\u5934\u4E0D\u4F1A\u5E26\u8FC7\u53BB\u3002"),
                editingActive && React.createElement(Note, { tone: "warn" }, "\u4FDD\u5B58\u5C06\u66F4\u65B0\u5F53\u524D\u8FDE\u63A5\u5E76\u77ED\u6682\u91CD\u542F Linux T3\u3002"),
                React.createElement("div", { className: "yxPresetActions" },
                    !editingActive && (React.createElement(B, { disabled: busy || !valid, onClick: () => commit('save', form.id) }, "\u4EC5\u4FDD\u5B58")),
                    React.createElement(B, { tone: "primary", disabled: busy || !valid, onClick: () => commit('save', form.id, true) }, editingActive ? '保存并应用' : '保存并切换')))))));
}
function Comparison() {
    const { s, open } = ui();
    const all = s.task.filter((t) => t.status === 'succeeded' && t.metrics);
    const [rid, choose] = state(''), [metric, change] = state(''), [focus, pick] = state(0);
    if (!all.length)
        return (React.createElement(Empty, { icon: "bars", title: "\u8FD8\u6CA1\u6709\u53EF\u6BD4\u8F83\u7684\u5B9E\u9A8C", sub: "\u5B9E\u9A8C\u7ED3\u675F\u540E\u53EF\u5728\u8FD9\u91CC\u6309\u51BB\u7ED3\u7684\u6570\u636E\u548C\u8BC4\u4EF7\u534F\u8BAE\u6BD4\u8F83\u5019\u9009\u3002" }));
    const refRound = named(s.round, rid) || named(s.round, all.at(-1).round);
    const rows = all.filter((t) => t.dataset_blob === refRound.dataset_blob &&
        t.split === refRound.split &&
        t.protocol === refRound.protocol &&
        t.idea === refRound.idea);
    const keys = Array.from(new Set(rows.flatMap((t) => Object.keys(t.metrics).filter((k) => typeof t.metrics[k] === 'number'))));
    const key = keys.includes(metric)
        ? metric
        : keys.find((k) => k.toLowerCase().includes('mae')) || keys[0];
    const tasks = rows.filter((t) => Number.isFinite(t.metrics[key]));
    const values = tasks.map((t) => t.metrics[key]);
    const lo = Math.min(...values), hi = Math.max(...values);
    const selected = Math.min(focus, Math.max(0, tasks.length - 1));
    const ratio = (v) => (hi === lo ? 0.5 : (v - lo) / (hi - lo));
    const loc = (n) => (values.length > 1 ? 6 + (n * 88) / (values.length - 1) : 50);
    const xy = values.map((v, n) => loc(n) * 6 + ',' + (141 - ratio(v) * 115));
    return (React.createElement(Panel, { title: "\u5019\u9009\u7ED3\u679C\u5BF9\u6BD4", sub: "\u53EA\u7EC4\u5408\u76F8\u540C\u60F3\u6CD5\u3001\u6570\u636E\u5FEB\u7167\u3001\u5212\u5206\u548C\u8BC4\u4EF7\u534F\u8BAE\u7684\u7ED3\u679C\u3002\u6A2A\u8F74\u6309\u767B\u8BB0\u987A\u5E8F\u6392\u5217\u3002" },
        React.createElement("div", { className: "padded detailStack" },
            React.createElement(Select, { title: "\u5BF9\u7167\u8F6E\u6B21", value: refRound.id, set: (v) => {
                    choose(v);
                    pick(0);
                }, options: s.round
                    .filter((r) => all.some((t) => t.round === r.id))
                    .map((x) => [x.id, x.name + ' · ' + short(x.commit)]) }),
            React.createElement("p", null,
                refRound.split,
                " \u00B7 ",
                refRound.protocol),
            React.createElement("div", { className: "actions" }, keys.map((k) => (React.createElement(B, { key: k, tone: k === key ? 'soft' : '', onClick: () => {
                    change(k);
                    pick(0);
                } }, k)))),
            tasks.length > 0 ? (React.createElement(React.Fragment, null,
                React.createElement("div", { className: "yxChart" },
                    React.createElement("div", { className: "between" },
                        React.createElement("small", null,
                            key,
                            " \u00B7 \u7B2C ",
                            selected + 1,
                            " \u6B21"),
                        React.createElement("b", null, values[selected])),
                    React.createElement("svg", { viewBox: "0 0 600 156", role: "img", "aria-label": key + '，按登记顺序 ' + values.join('，') },
                        [26, 55, 84, 113, 141].map((y) => (React.createElement("line", { x1: "20", x2: "580", y1: y, y2: y, key: y, stroke: "#d6e7e2", strokeDasharray: "5 3" }))),
                        React.createElement("polyline", { points: xy.join(' '), stroke: "#087465", fill: "none", strokeWidth: "2.5", strokeLinejoin: "round" }),
                        values.map((v, n) => (React.createElement("circle", { key: n, cx: loc(n) * 6, cy: 141 - ratio(v) * 115, r: n === selected ? 7 : 4.5, stroke: "white", strokeWidth: 2, fill: n === selected ? '#b06522' : '#087465', onClick: () => pick(n) },
                            React.createElement("title", null, v))))),
                    React.createElement("div", { className: "between" },
                        React.createElement("small", null,
                            "\u6700\u5C0F ",
                            lo),
                        React.createElement("small", null,
                            "\u6700\u5927 ",
                            hi))),
                React.createElement("div", { className: "yxRows" }, tasks.map((t, n) => (React.createElement("button", { key: t.id, className: 'yxDecision ' + (selected === n ? 'yxChosen' : ''), onClick: () => pick(n) },
                    React.createElement("div", null,
                        React.createElement("b", null, '#' + (n + 1) + '　' + lookup(s.variant, t.variant)),
                        React.createElement("p", null,
                            Object.entries(t.config)
                                .map(([k, v]) => k + ' = ' + v)
                                .join(' · ') || '默认配置',
                            ' ',
                            "\u00B7 ",
                            t.seconds.toFixed(2),
                            " \u79D2")),
                    React.createElement("span", null, values[n]))))),
                React.createElement(B, { icon: "arrow", onClick: () => open(React.createElement(Log, { t: tasks[selected] })) }, "\u67E5\u770B\u9009\u4E2D\u5C1D\u8BD5\u53CA\u539F\u59CB\u6307\u6807"))) : (React.createElement(Note, null, "\u6240\u9009\u8F6E\u6B21\u6CA1\u6709\u53EF\u5C55\u793A\u7684\u6570\u503C\u6307\u6807\u3002")))));
}
function App() {
    const [s, setS] = state(null), [page, setPage] = state('home'), [popup, show] = state(null), [busy, setBusy] = state(false), [error, setError] = state(''), [toast, setToast] = state(''), [offline, setOffline] = state(''), [login, setLogin] = state(false), [mobile, setMobile] = state(false), [focus, setFocus] = state('');
    const pid = ref(''), seq = ref(0), serial = ref(0), alive = ref(true), events = ref(null), retry = ref(null), notice = ref(null), control = ref(false), turn = ref(false);
    const direct = location.hostname === 'localhost';
    const ensureSession = async () => {
        if (direct)
            await request('/api/local-session', {});
    };
    const notify = (v) => {
        setToast(v);
        clearTimeout(notice.current);
        notice.current = setTimeout(() => setToast(''), 4000);
    };
    const open = (el) => {
        setError('');
        show(el);
    };
    const close = () => {
        setError('');
        show(null);
    };
    const go = (key, id = '') => {
        setPage(key);
        setMobile(false);
        setFocus(id);
        close();
        window.scrollTo(0, 0);
    };
    const refresh = async (newid = pid.current) => {
        const n = ++serial.current;
        try {
            const path = '/api/state' + (newid ? '?project=' + encodeURIComponent(newid) : '');
            const data = await request(path).catch(async (e) => {
                if (!direct || e.status !== 401)
                    throw e;
                await ensureSession();
                return request(path);
            });
            if (n !== serial.current || !alive.current)
                return;
            pid.current = data.project?.id || '';
            seq.current = data.cursor;
            control.current = data.my_control > data.now;
            setS(data);
            setOffline('');
            setLogin(false);
            return data;
        }
        catch (e) {
            if (e.status === 401)
                setLogin(true);
            else
                setOffline(e.message || '连接中断');
            throw e;
        }
    };
    const reconnect = () => {
        clearTimeout(retry.current);
        events.current?.close();
        if (!alive.current)
            return;
        const src = new EventSource('/api/events?after=' + seq.current);
        events.current = src;
        const tick = async () => {
            src.close();
            try {
                await refresh();
                if (src === events.current)
                    reconnect();
            }
            catch {
                if (alive.current)
                    retry.current = setTimeout(sync, 3200);
            }
        };
        src.onmessage = tick;
        src.addEventListener('refresh', tick);
        src.onerror = () => {
            src.close();
            if (src === events.current && alive.current) {
                setOffline('事件流中断，正在重新获取状态');
                retry.current = setTimeout(sync, 2000);
            }
        };
    };
    const sync = async () => {
        try {
            await refresh();
            reconnect();
        }
        catch (e) {
            if (e.status !== 401 && alive.current)
                retry.current = setTimeout(sync, 3500);
        }
    };
    const boot = async () => {
        const ticket = new URLSearchParams(location.hash.slice(1)).get('login');
        if (direct) {
            try {
                await ensureSession();
            }
            catch (e) {
                if (e.status === 403) {
                    setLogin(true);
                    return;
                }
            }
        }
        else if (ticket) {
            history.replaceState(null, '', location.pathname);
            try {
                await request('/api/login', { ticket });
            }
            catch { }
        }
        await sync();
    };
    effect(() => {
        alive.current = true;
        boot();
        const pulse = setInterval(() => {
            if (pid.current && control.current)
                send('control.beat', {}, pid.current).catch(() => {
                    control.current = false;
                    sync();
                });
        }, 4000);
        const onKey = (e) => {
            if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
                e.preventDefault();
                open(React.createElement(Search, null));
            }
        };
        window.addEventListener('keydown', onKey);
        return () => {
            alive.current = false;
            clearInterval(pulse);
            clearTimeout(retry.current);
            events.current?.close();
            window.removeEventListener('keydown', onKey);
        };
    }, []);
    const choose = async (id) => {
        await refresh(id);
        go('home');
    };
    const call = async (action, args = {}, project = pid.current || null) => send(action, args, project);
    const run = async (fn) => {
        if (turn.current)
            return;
        turn.current = true;
        setBusy(true);
        setError('');
        try {
            return await fn();
        }
        catch (e) {
            let msg = e.message || '请求失败，请核对事件记录';
            if (e.info?.error === 'STALE_REVISION')
                msg += '。已重新载入最新状态，请关闭后重新比较。';
            setError(msg);
            notify(msg);
            if (e.status === 401) {
                if (direct)
                    sync();
                else
                    setLogin(true);
            }
            if (e.info?.error === 'STALE_REVISION')
                refresh().catch(() => { });
        }
        finally {
            turn.current = false;
            setBusy(false);
        }
    };
    const act = async (action, args = {}, msg = '操作已保存', after = null) => {
        const result = await call(action, args);
        await refresh();
        close();
        notify(msg);
        if (after)
            after(result);
        return result;
    };
    const confirm = (title, sub, action, button = '确认', danger = false) => open(React.createElement(Confirm, { title, sub, action, button, danger }));
    if (login || !s)
        return (React.createElement("div", { className: "gate" },
            React.createElement(Logo, null),
            React.createElement("h2", null, login
                ? direct
                    ? '未能建立本机会话'
                    : '请从本机启动器进入研序'
                : offline
                    ? '正在重新连接'
                    : '正在载入本机研究空间'),
            React.createElement("p", null, login
                ? direct
                    ? '请在本机浏览器中打开此地址，并允许本站使用 Cookie。'
                    : '当前登录链接已过期或已使用。重新打开启动器可取得一次性入口。'
                : offline || '正在核对本地服务与运行状态…'),
            login && (React.createElement(B, { icon: "reload", onClick: sync }, "\u91CD\u8BD5"))));
    const p = s.project, waiting = s.decision?.filter(pending).length || 0;
    const value = {
        s,
        p,
        open,
        close,
        go,
        choose,
        notify,
        confirm,
        refresh,
        call,
        act,
        run,
        busy,
        error,
        focus,
        page,
    };
    const Page = {
        home: Home,
        graph: Graph,
        run: Runs,
        inbox: Inbox,
        chip: ResearchCompute,
        work: Works,
        asset: Assets,
        report: Reports,
        tune: Settings,
    }[page];
    return (React.createElement(Context.Provider, { value: value },
        React.createElement("div", { className: 'shell ' + (mobile ? 'mobile' : '') },
            React.createElement("div", { className: "scrim", onClick: () => setMobile(false) }),
            React.createElement("aside", null,
                React.createElement("button", { className: "brand", onClick: () => go('home') },
                    React.createElement(Logo, null),
                    React.createElement("b", null, "\u7814\u5E8F"),
                    React.createElement("span", null, "Research Hub")),
                React.createElement("button", { className: "projectPicker", onClick: () => open(React.createElement(ProjectPicker, null)) },
                    React.createElement("span", { className: "projectIcon" },
                        React.createElement(Icon, { name: "folder" })),
                    React.createElement("span", null, p?.name || '选择项目'),
                    React.createElement(Icon, { name: "down", size: 14 })),
                React.createElement("nav", null, nav.map(([icon, name], i) => (React.createElement(React.Fragment, { key: icon },
                    [0, 5, 8].includes(i) && (React.createElement("div", { className: "navCaption" }, i === 0 ? '研究空间' : i === 5 ? '成果与记录' : '系统管理')),
                    React.createElement("button", { disabled: !p && i > 0, onClick: () => go(icon), className: page === icon ? 'current' : '' },
                        React.createElement(Icon, { name: icon, size: 18 }),
                        name,
                        icon === 'inbox' && waiting > 0 && React.createElement("span", { className: "count" }, waiting)))))),
                React.createElement("div", { className: "asideBottom" },
                    React.createElement("button", { onClick: () => open(React.createElement(SystemHealth, null)), className: "worker" },
                        React.createElement("div", null,
                            React.createElement("i", { className: 'led ' + (!offline ? 'ok' : '') }),
                            offline ? '正在重连' : '本机服务在线',
                            React.createElement(Icon, { name: "right", size: 14 })),
                        React.createElement("small", null,
                            s.platform === 'windows' ? 'Windows' : 'WSL',
                            " \u00B7 ",
                            s.health.cpu ? 'CPU 隔离可用' : '执行能力受限')),
                    React.createElement("button", { className: "asideBtn", onClick: () => open(React.createElement(ProjectPicker, null)) },
                        React.createElement(Icon, { name: "plus" }),
                        "\u65B0\u5EFA\u6216\u5207\u6362\u9879\u76EE"))),
            React.createElement("main", null,
                React.createElement("header", { className: "top" },
                    React.createElement("button", { className: "navToggle", onClick: () => setMobile(true), "aria-label": "\u5BFC\u822A" },
                        React.createElement(Icon, { name: "menu" })),
                    React.createElement("div", { className: "trail" },
                        React.createElement("button", { onClick: () => open(React.createElement(ProjectPicker, null)) }, "\u6211\u7684\u9879\u76EE"),
                        React.createElement(Icon, { name: "right", size: 14 }),
                        React.createElement("strong", null, nav.find((x) => x[0] === page)[1])),
                    React.createElement(T3Entry, { compact: true }),
                    s.t3.presets && (React.createElement("button", { className: "yxPresetEntry", title: "Linux T3 \u4F9B\u5E94\u5546\u4E0E\u5BC6\u94A5", "aria-label": "\u4F9B\u5E94\u5546\u9884\u8BBE", onClick: () => open(React.createElement(ProviderPresets, null)) },
                        React.createElement(Icon, { name: "tune", size: 16 }),
                        React.createElement("span", null, "\u4F9B\u5E94\u5546\u9884\u8BBE"))),
                    s.mobile?.available && (React.createElement("button", { className: "yxPhoneEntry", "aria-label": "\u624B\u673A\u5BA1\u6279", title: "\u624B\u673A\u5BA1\u6279", onClick: () => open(React.createElement(PhoneApproval, null)) },
                        React.createElement(PhoneIcon, null),
                        React.createElement("span", null, "\u624B\u673A\u5BA1\u6279"))),
                    React.createElement("button", { className: "searchTop", onClick: () => open(React.createElement(Search, null)) },
                        React.createElement(Icon, { name: "search", size: 16 }),
                        React.createElement("span", null, "\u641C\u7D22\u9879\u76EE\u6216\u60F3\u6CD5"),
                        React.createElement("kbd", null, "Ctrl K")),
                    p && (React.createElement("button", { className: "miniInbox", onClick: () => go('inbox'), title: "\u5F85\u5904\u7406" },
                        React.createElement(Icon, { name: "inbox", size: 19 }),
                        waiting > 0 && React.createElement("i", null))),
                    React.createElement("button", { className: "account", onClick: () => open(React.createElement(SystemHealth, null)), title: "\u670D\u52A1\u4E0E\u8BBF\u95EE\u8303\u56F4" },
                        React.createElement(Icon, { name: "shield", size: 18 }),
                        "\u672C\u5730")),
                React.createElement("div", { className: "canvas" },
                    offline && React.createElement(Note, { tone: "warn" },
                        offline,
                        "\u3002\u663E\u793A\u4E0A\u6B21\u72B6\u6001\uFF0C\u91CD\u8FDE\u540E\u5C06\u4EE5\u670D\u52A1\u7AEF\u5FEB\u7167\u4E3A\u51C6\u3002"),
                    s.notice && React.createElement(Note, { tone: "warn" }, s.notice),
                    s.unresolved?.length > 0 && (React.createElement(Note, { tone: "warn" },
                        "\u5B58\u5728 ",
                        s.unresolved.length,
                        " \u9879\u6587\u4EF6\u64CD\u4F5C\u9700\u8981\u6838\u5B9E\uFF0C\u8BF7\u52FF\u91CD\u590D\u6D3E\u53D1\u3002",
                        React.createElement(Data, { title: "\u67E5\u770B\u73B0\u573A", data: s.unresolved }))),
                    p ? React.createElement(Page, { key: p.id + page }) : React.createElement(Welcome, null))),
            popup,
            toast && (React.createElement("div", { className: "toast", role: "status" }, toast)))));
}
function Welcome() {
    const { open } = ui();
    return (React.createElement(React.Fragment, null,
        React.createElement(Head, { title: "\u6211\u7684\u7814\u7A76\u7A7A\u95F4", sub: "\u5728\u672C\u673A\u7EC4\u7EC7\u7814\u7A76\u60F3\u6CD5\u3001\u5B9E\u9A8C\u4E0E\u53EF\u590D\u8DD1\u7684\u5DE5\u7A0B\u3002" }),
        React.createElement("section", { className: "welcome" },
            React.createElement("div", { className: "heroWords" },
                React.createElement("div", { className: "kicker" }, "\u7814\u7A76\u8D77\u70B9"),
                React.createElement("h2", null, "\u4ECE\u4E00\u4E2A\u95EE\u9898\u5F00\u59CB"),
                React.createElement("p", null, "\u53EF\u4EE5\u5E26\u7740\u8BBA\u6587\u548C\u6E90\u7801\u8FDB\u5165\uFF0C\u4E5F\u53EF\u4EE5\u5148\u8BB0\u5F55\u60F3\u6CD5\u3002\u6BCF\u4E2A\u65B9\u6848\u90FD\u4FDD\u7559\u72EC\u7ACB\u7684\u4EE3\u7801\u3001\u7248\u672C\u548C\u8BC1\u636E\u3002"),
                React.createElement("div", { className: "actions" },
                    React.createElement(B, { tone: "primary", icon: "plus", onClick: () => open(React.createElement(NewProject, null)) }, "\u65B0\u5EFA\u7814\u7A76\u9879\u76EE"),
                    React.createElement(B, { icon: "play", onClick: () => open(React.createElement(NewProject, { demo: true })) }, "\u4F53\u9A8C\u5408\u6210\u6837\u4F8B"))),
            React.createElement(DotCloud, null)),
        React.createElement(Panel, { title: "\u7814\u7A76\u6D41\u7A0B", kind: "flowPanel" },
            React.createElement("div", { className: "steps" }, [
                ['graph', '提出想法', '保留多段原文，区分偏好和硬约束。'],
                ['run', '对照实验', '审查实验边界，按授权执行独立方案。'],
                ['work', '交付成果', '固定来源与模块，在干净目录复跑验证。'],
            ].map(([i, t, d], n) => (React.createElement("div", { key: i },
                React.createElement("span", { className: "softIcon" },
                    React.createElement(Icon, { name: i, size: 20 })),
                React.createElement("div", null,
                    React.createElement("h3", null, t),
                    React.createElement("p", null, d))))))),
        React.createElement("p", { className: "footnote" }, "\u672C\u673A\u9694\u79BB\u8FD0\u884C \u00B7 \u9ED8\u8BA4\u5173\u95ED\u771F\u5B9E\u8BAD\u7EC3\u548C\u6A21\u578B\u81EA\u52A8\u6D3E\u53D1")));
}
function Search() {
    const { s, go, choose, run } = ui(), [q, set] = state('');
    const ok = (x) => x.toLowerCase().includes(q.trim().toLowerCase());
    return (React.createElement(Dialog, { title: "\u641C\u7D22\u7814\u7A76\u7A7A\u95F4" },
        React.createElement("input", { autoFocus: true, placeholder: "\u9879\u76EE\u540D\u3001\u60F3\u6CD5\u7F16\u53F7\u6216\u5173\u952E\u8BCD", value: q, onChange: (e) => set(e.target.value) }),
        React.createElement("div", { className: "list" },
            s.projects
                .filter((p) => ok(p.id + p.name))
                .map((p) => (React.createElement("button", { key: p.id, onClick: () => run(() => choose(p.id)) },
                React.createElement(Icon, { name: "folder" }),
                p.name,
                React.createElement(Icon, { name: "right" })))),
            s.idea
                ?.filter((i) => ok(i.id + ' I' + i.number + ' ' + i.name + i.goal))
                .map((i) => (React.createElement("button", { key: i.id, onClick: () => go('graph', i.id) },
                React.createElement("code", null,
                    "I",
                    i.number),
                i.name,
                React.createElement(Tag, { s: i.status })))))));
}
function ProjectPicker() {
    const { s, p, open, choose, run } = ui();
    return (React.createElement(Dialog, { title: "\u6211\u7684\u9879\u76EE", sub: "\u9879\u76EE\u72EC\u7ACB\u4FDD\u5B58\uFF0C\u4E0D\u5171\u4EAB\u4EE3\u7801\u4E0E\u79D1\u7814\u8D44\u4EA7\u3002", actions: React.createElement(React.Fragment, null,
            React.createElement(B, { onClick: () => open(React.createElement(NewProject, { demo: true })) }, "\u5408\u6210\u6837\u4F8B"),
            React.createElement(B, { tone: "primary", icon: "plus", onClick: () => open(React.createElement(NewProject, null)) }, "\u65B0\u5EFA\u9879\u76EE")) },
        React.createElement("div", { className: "list" }, s.projects.map((row) => (React.createElement("button", { key: row.id, onClick: () => run(() => choose(row.id)) },
            React.createElement("span", { className: "softIcon" },
                React.createElement(Icon, { name: "folder" })),
            React.createElement("div", { className: "grow" },
                React.createElement("b", null, row.name),
                React.createElement("p", null,
                    row.ideas,
                    " \u4E2A\u60F3\u6CD5 \u00B7 ",
                    row.pending,
                    " \u9879\u5F85\u5904\u7406 \u00B7 ",
                    row.works,
                    " \u4EFD\u53EF\u8FD0\u884C\u5DE5\u7A0B")),
            row.id === p?.id && React.createElement(Icon, { name: "check" }))))),
        !s.projects.length && React.createElement(Empty, { title: "\u6682\u65E0\u9879\u76EE" })));
}
function NewProject({ demo = false }) {
    const { call, choose, notify, run } = ui(), [f, set, bind] = useForm({
        name: demo ? '点云几何与纹理联合优化' : '',
        goal: '',
        paper: '',
        source: demo ? '@fixture' : '',
        skip: true,
    });
    const [scan, scanned] = state(null), [ok, checked] = state(false);
    const inspect = async () => {
        const out = await call('import.preview', { source: f.source }, null);
        scanned(out);
        checked(false);
    };
    effect(() => {
        if (demo)
            run(inspect);
    }, []);
    const save = async () => {
        const p = await call(demo ? 'demo.prepare' : 'project.create', { ...f, confirmed: ok, signature: scan?.signature }, null);
        await choose(p.id);
        notify(demo ? '样例已建立，尚未执行任何实验' : '项目已建立');
    };
    return (React.createElement(Dialog, { title: demo ? '建立隔离样例' : '新建研究项目', sub: demo
            ? '15 个合成点 · 5 个初始想法 · 一份多父提案 · 三份成果计划'
            : '有论文、无论文或空白工程均可开始。', actions: React.createElement(Submit, { icon: "plus", disabled: !f.name.trim() || (!demo && !f.goal.trim()) || (!!f.source && (!scan || !ok)), onClick: save }, demo ? '创建样例' : '建立项目') },
        React.createElement(FieldInput, { title: "\u9879\u76EE\u540D\u79F0", ...bind('name'), placeholder: "\u4F8B\u5982\uFF0C\u5BA4\u5185\u70B9\u4E91\u51E0\u4F55\u4F18\u5316", maxLength: 100 }),
        demo ? (React.createElement(Note, null, "\u5C06\u7528\u5185\u7F6E\u4EE3\u7801\u5EFA\u7ACB\u53EA\u8BFB\u539F\u7248\u4E0E 6 \u4E2A\u72EC\u7ACB\u65B9\u6848\u3002\u4E0D\u4F1A\u66FF\u4F60\u5BA1\u6279\u3001\u542F\u52A8\u5B9E\u9A8C\u6216\u8C03\u7528\u6A21\u578B\u3002")) : (React.createElement(React.Fragment, null,
            React.createElement(FieldInput, { title: "\u7814\u7A76\u76EE\u6807", ...bind('goal'), area: 3, placeholder: "\u5E0C\u671B\u9A8C\u8BC1\u4EC0\u4E48\uFF0C\u600E\u6837\u8861\u91CF\uFF1F" }),
            React.createElement(FieldInput, { title: "\u79CD\u5B50\u8BBA\u6587\uFF08\u53EF\u9009\uFF09", ...bind('paper'), placeholder: "\u8BBA\u6587\u6807\u9898\u3001DOI \u6216\u6587\u732E\u7F16\u53F7" }),
            React.createElement(FieldInput, { title: "\u539F\u7248\u6E90\u7801\uFF08\u53EF\u9009\uFF09", value: f.source, set: (v) => {
                    set('source', v);
                    scanned(null);
                    checked(false);
                }, placeholder: "\u5BFC\u5165\u76EE\u5F55\u4E2D\u7684\u5B50\u6587\u4EF6\u5939\u540D", hint: "\u5C06\u6E90\u7801\u526F\u672C\u653E\u8FDB\u6570\u636E\u6839\u4E0B\u7684 imports \u5B50\u76EE\u5F55\u3002\u7559\u7A7A\u65F6\u521B\u5EFA\u65E0\u539F\u7248\u5DE5\u7A0B\u3002" }),
            f.source && (React.createElement("div", { className: "row" },
                React.createElement(B, { onClick: () => run(inspect), icon: "search" }, "\u9884\u89C8\u6E05\u5355"),
                React.createElement(Check, { ...bind('skip') }, "\u5148\u8DF3\u8FC7\u590D\u73B0"))))),
        scan && (React.createElement(React.Fragment, null,
            React.createElement("h3", null,
                "\u7EB3\u5165 ",
                scan.manifest.files.length,
                " \u4E2A\u6587\u4EF6 \u00B7 \u6392\u9664 ",
                scan.manifest.excluded.length,
                " \u9879"),
            React.createElement("p", null,
                scan.manifest.git,
                " \u00B7 \u4FEE\u6539\u6216\u672A\u8DDF\u8E2A ",
                scan.manifest.dirty.length,
                " \u9879"),
            React.createElement("div", { className: "manifest" },
                scan.manifest.files.map((x) => (React.createElement("div", { key: x.path },
                    React.createElement(Icon, { name: "check", size: 14 }),
                    React.createElement("code", null, x.path),
                    React.createElement("span", null,
                        x.size,
                        " B")))),
                scan.manifest.excluded.map((x) => (React.createElement("div", { key: x.path },
                    React.createElement(Icon, { name: "close", size: 14 }),
                    React.createElement("code", null, x.path),
                    React.createElement("span", null, x.reason))))),
            scan.manifest.dirty.length > 0 && React.createElement(Data, { title: "\u6709\u53D8\u52A8\u7684\u6587\u4EF6", data: scan.manifest.dirty }),
            React.createElement(Check, { value: ok, set: checked }, "\u5DF2\u6838\u5BF9\u6E05\u5355\uFF0C\u786E\u8BA4\u5FC5\u8981\u6587\u4EF6\u9F50\u5907\uFF0C\u5E76\u540C\u610F\u5EFA\u7ACB\u53EA\u8BFB\u5FEB\u7167\u3002")))));
}
function SystemHealth() {
    const { s, act, confirm, close, p } = ui(), h = s.health;
    return (React.createElement(Dialog, { title: "\u672C\u673A\u670D\u52A1\u4E0E\u80FD\u529B", sub: "\u53EA\u7EDF\u8BA1\u672C\u7CFB\u7EDF\u53D7\u63A7\u8303\u56F4\u5185\u7684\u8D44\u6E90\u3002", actions: p && (React.createElement(B, { tone: "danger", icon: "stop", onClick: () => confirm('停止全部受管工作', '所有项目将停止派发，并要求受管执行器停止。无法核实归属的进程会保留为待核实。', () => act('run.stop', { scope: 'all' }, '已登记停止，请核对任务状态'), '停止全部', true) }, "\u505C\u6B62\u5168\u90E8\u53D7\u7BA1\u5DE5\u4F5C")) },
        React.createElement(Pair, { k: "\u672C\u5730\u8FDE\u63A5", v: location.origin }),
        React.createElement(Pair, { k: "\u4F1A\u8BDD", v: "T3 \u4E3B\u4F1A\u8BDD \u00B7 \u901A\u8FC7 MCP \u5173\u8054" }),
        React.createElement(Pair, { k: "\u6A21\u578B\u8BF7\u6C42", v: s.resources.active + ' / 15 · 局部计数，全局未知' }),
        React.createElement(Pair, { k: "\u672A\u77E5\u5360\u7528", v: s.resources.unknown + ' 路' }),
        React.createElement(Pair, { k: "CPU", v: h.cpu ? '隔离检查通过' : '不可用' }),
        React.createElement(Pair, { k: "GPU", v: h.gpu?.name || '未知' }),
        React.createElement(Pair, { k: "GPU \u8C03\u5EA6", v: s.validation_policy?.gpu_live ? (s.validation_policy.gpu_sharing ? "训练独占 · 轻量推理与评估可共享" : "单卡排队") : "关闭 · 未核实受管设备" }),
        React.createElement(Pair, { k: "\u4E2A\u4EBA\u77E5\u8BC6\u5E93", v: h.knowledge?.state || '未刷新' }),
        React.createElement(Pair, { k: "\u76D1\u6D4B\u4E8E", v: date(h.updated, true) }),
        React.createElement(Note, null, s.autonomous ? '关闭浏览器不停止自主任务。暂停项目会停止当前受管 GPU 作业，保留已写入的检查点。' : '交互任务在授权宽限结束时停止。退出整个服务请使用本地停止入口。')));
}
function Control() {
    const { p, s, act, confirm } = ui(), on = s.my_control > s.now, batch = s.batch.some((b) => b.status === 'active');
    const ask = (scope) => confirm(scope === 'pause' ? '暂停新派发' : scope === 'resume' ? '恢复项目' : '停止当前项目', scope === 'pause'
        ? s.autonomous ? '暂停派发、受管 CPU 执行与新模型唤起。' : '已运行任务继续，暂停接收新的执行任务。'
        : scope === 'resume'
            ? '允许项目重新排队。已取消的任务不会重启。'
            : '停止派发，撤销访问授权并通知本项目的受管进程退出。', () => act('run.stop', { scope, revision: p.revision }, '已更新项目控制状态'), scope === 'pause' ? '暂停派发' : scope === 'resume' ? '恢复' : '停止', scope === 'project');
    return (React.createElement("div", { className: "actions" },
        React.createElement(B, { icon: p.paused ? 'play' : 'pause', onClick: () => ask(p.paused ? 'resume' : 'pause') }, p.paused ? '恢复项目' : '暂停派发'),
        !p.stopped && React.createElement(Tool, { icon: "stop", title: "\u505C\u6B62\u9879\u76EE", onClick: () => ask('project') }),
        !s.autonomous && !p.stopped && !batch && (React.createElement(Submit, { tone: on ? 'soft' : 'primary', icon: on ? 'check' : 'play', onClick: () => on
                ? act('control.end', {}, '已结束当前交互授权')
                : act('review.request', { kind: 'control' }, '已提交至 T3，请确认授权范围') }, on ? '结束交互' : '申请交互运行'))));
}
function Metric({ icon, title, value, unit, desc, tone = '', onClick }) {
    return (React.createElement("button", { className: 'metric ' + tone, onClick: onClick },
        React.createElement("div", null,
            React.createElement(Icon, { name: icon }),
            title),
        React.createElement("strong", null,
            value,
            unit && React.createElement("small", null, unit)),
        React.createElement("p", null, desc)));
}
function InfoGPU() {
    const { s, open } = ui(), gpu = s.health.gpu, stale = !s.health.updated || Date.now() / 1000 - s.health.updated > 45;
    return (React.createElement(Panel, { title: "\u8BA1\u7B97\u8D44\u6E90", action: React.createElement(Tool, { icon: "info", title: "\u80FD\u529B\u8BF4\u660E", onClick: () => open(React.createElement(SystemHealth, null)) }) },
        React.createElement("div", { className: "res" },
            React.createElement("div", { className: "row" },
                React.createElement(Icon, { name: "chip" }),
                React.createElement("b", null, gpu?.name || '暂无设备读数')),
            gpu && (React.createElement(React.Fragment, null,
                React.createElement("div", { className: "progress" },
                    React.createElement("i", { style: { width: (100 * (gpu.total - gpu.free)) / gpu.total + '%' } })),
                React.createElement("div", { className: "between caption" },
                    React.createElement("span", null, stale ? '读数可能已过期' : '全设备显存占用'),
                    React.createElement("span", null,
                        ((gpu.total - gpu.free) / 1024).toFixed(1),
                        " / ",
                        (gpu.total / 1024).toFixed(1),
                        " GiB")))),
            React.createElement("div", { className: "resourceLine" },
                React.createElement(StatusLine, { value: s.resources.active + ' / 15', label: "\u53D7\u63A7 API \u5728\u9014", good: false }),
                React.createElement("p", null, "\u5C40\u90E8\u8BA1\u6570\uFF0C\u5168\u5C40\u672A\u77E5")),
            React.createElement(StatusLine, { value: s.validation_policy?.gpu_live ? "已启用" : "关闭", label: "GPU \u81EA\u52A8\u8BAD\u7EC3", good: s.validation_policy?.gpu_live }),
            React.createElement("p", null, s.validation_policy?.gpu_live ? (s.validation_policy.gpu_sharing ? "轻量推理和评估可共享，训练独占" : "单卡排队") : "未核实受管设备或运行环境"))));
}
function Home() {
    const { s, p, open, go, act, confirm, run, call } = ui(), running = s.task.filter(active), waiting = s.decision.filter(pending), batch = s.batch.find((b) => b.status === 'active');
    const c = s.idea.filter((i) => i.status === 'active').length;
    return (React.createElement(React.Fragment, null,
        React.createElement("div", { className: "overline" },
            React.createElement("span", { className: 'led ' + (!p.paused && (s.autonomous || batch || s.control_until > s.now) ? 'ok' : '') }),
            p.stopped
                ? '项目已停止'
                : p.paused
                    ? '已暂停派发'
                    : batch
                        ? '已授权批次'
                        : s.control_until > s.now
                            ? '交互授权中'
                            : s.autonomous ? '方向内自主验证' : '交互模式 · 等待授权',
            p.fixture && React.createElement(Tag, { tone: "amber" }, "\u5408\u6210\u6837\u4F8B")),
        React.createElement(Head, { title: p.name, sub: p.goal },
            React.createElement(Control, null)),
        React.createElement("div", { className: "metrics" },
            React.createElement(Metric, { icon: "bulb", title: "\u7814\u7A76\u60F3\u6CD5", value: s.idea.length, desc: c + ' 个已激活 · ' + s.variant.length + ' 种方案', onClick: () => go('graph') }),
            React.createElement(Metric, { icon: "run", title: "\u6267\u884C\u4E2D", value: running.length, desc: s.task.filter((t) => t.status === 'queued').length +
                    ' 个排队 · ' +
                    s.task.filter((t) => t.status === 'succeeded').length +
                    ' 个已完成', onClick: () => go('run') }),
            React.createElement(Metric, { icon: "inbox", tone: "orange", title: "\u7B49\u5F85\u51B3\u7B56", value: waiting.length, desc: waiting.filter((x) => x.type !== 'question').length +
                    ' 项审批 · ' +
                    waiting.filter((x) => x.type === 'question').length +
                    ' 个问题', onClick: () => go('inbox') }),
            React.createElement(Metric, { icon: "work", title: "\u53EF\u8FD0\u884C\u5DE5\u7A0B", value: s.work.filter((w) => w.status === 'runnable').length, unit: '/ ' + s.work.length, desc: s.work.filter((w) => w.status === 'planned').length + ' 份计划待集成', onClick: () => go('work') })),
        s.autonomous && React.createElement(Panel, { title: "\u81EA\u4E3B\u9A8C\u8BC1", sub: "\u65B9\u5411\u548C\u786C\u6027\u8981\u6C42\u7531\u4F60\u51B3\u5B9A\u3002\u9636\u6BB5\u3001\u6838\u9A8C\u3001\u91CD\u9009\u548C\u4FEE\u590D\u91CD\u8DD1\u81EA\u52A8\u8C03\u5EA6\u3002", action: React.createElement(B, { onClick: () => act('run.stop', { scope: 'pause_all' }, '已暂停所有项目') }, "\u5168\u5C40\u6682\u505C") },
            React.createElement("div", { className: "padded detailStack" },
                (s.validation_policy.load?.scopes || []).map(x => React.createElement(Pair, { key: x.scope, k: x.scope, v: 'CPU ' + x.cpu + '%　内存 ' + x.memory + '%　·　各限 80%' })),
                !s.validation_policy.load && React.createElement(Note, null, "\u6B63\u5728\u7B49\u5F85\u4E3B\u673A\u8D1F\u8F7D\u91C7\u6837\uFF0C\u6682\u505C\u65B0\u6D3E\u53D1"),
                React.createElement(Pair, { k: "CPU \u5E76\u53D1", v: (s.platform === "windows" ? "Windows · " : "Ubuntu · ") + (s.validation_policy.cpu_runtime || "系统环境") + " · 全部可用核心，达到 80% 后新任务排队" }),
                React.createElement(Pair, { k: "\u8D44\u6E90\u89C4\u5219", v: "CPU \u5355\u6B21\u6700\u957F 2 \u5C0F\u65F6 \u00B7 \u6BCF Idea \u5171 8 GPU \u5C0F\u65F6 \u00B7 API \u8D39\u7528\u4E0D\u9650\u989D" }),
                React.createElement(Pair, { k: "\u663E\u5361\u6267\u884C", v: s.validation_policy.gpu_live ? s.validation_policy.gpu_name + " · 训练、微调和续训独占" : s.validation_policy.gpu_missing.join("、") }),
                s.validation_policy.gpu_sharing && React.createElement(Pair, { k: "\u63A8\u7406\u4E0E\u8BC4\u4F30", v: '每项 ≤ ' + s.validation_policy.gpu_sharing.max_mib / 1024 + ' GiB，最多 ' + s.validation_policy.gpu_sharing.max_jobs + ' 项并发 · 同一 Idea 重叠时间只扣一次' }),
                s.gpu_job.filter(j => !j.simulated && j.status !== "closed").map(j => React.createElement(Pair, { key: j.id, k: lookup(s.idea, j.idea), v: (j.mode === "shared" ? "共享" : "独占") + (j.memory_mib ? " · 申报 " + j.memory_mib + " MiB" : "") + " · " + (j.status === "releasing" ? "正在核实显卡释放" : "运行 " + j.charged + " 秒 · " + (j.deadline ? "最晚 " + date(j.deadline) : "准备启动")) })),
                !!s.notifications.length && React.createElement("h3", null, "\u901A\u77E5 \u00B7 \u65E0\u9700\u5BA1\u6279"),
                [...s.notifications].sort((a, b) => b.at.localeCompare(a.at)).slice(0, 6).map(n => React.createElement(Pair, { key: n.id, k: lookup(s.idea, n.idea) || '项目', v: n.message })),
                React.createElement(Data, { title: "\u9636\u6BB5\u8BB0\u5F55\u3001\u9884\u7B97\u53D8\u66F4\u4E0E\u4EA4\u4ED8", data: [...s.validation, ...s.allocation, ...s.notifications] }))),
        React.createElement(ResearchBar, null),
        React.createElement(DesktopConversations, null),
        React.createElement("div", { className: "columns" },
            React.createElement("div", { className: "stack" },
                React.createElement(Panel, { title: "\u60F3\u6CD5\u6F14\u5316", sub: s.idea.length ? '按方向查看分支与继承关系' : '建立第一个可追溯的研究节点', action: React.createElement("div", { className: "row" },
                        React.createElement(B, { icon: "plus", onClick: () => open(React.createElement(IdeaForm, null)) }, "\u65B0\u60F3\u6CD5"),
                        React.createElement(Tool, { title: "\u67E5\u770B\u5168\u90E8\u6F14\u5316", icon: "arrow", onClick: () => go('graph') })) }, s.idea.length ? (React.createElement(Tree, { compact: true, ideas: s.idea })) : (React.createElement(Empty, { title: "\u8FD8\u6CA1\u6709\u7814\u7A76\u60F3\u6CD5", sub: "\u8BB0\u5F55\u591A\u6BB5\u539F\u6587\u3001\u504F\u597D\u4E0E\u4E0D\u53EF\u53D8\u66F4\u7684\u6761\u4EF6\u3002", icon: "graph" },
                    React.createElement(B, { tone: "primary", icon: "plus", onClick: () => open(React.createElement(IdeaForm, null)) }, "\u63D0\u51FA\u60F3\u6CD5")))),
                React.createElement(Panel, { title: "\u6700\u8FD1\u52A8\u6001", action: React.createElement(B, { tone: "link", onClick: () => go('report') },
                        "\u68C0\u7D22\u8F68\u8FF9 ",
                        React.createElement(Icon, { name: "right", size: 14 })) },
                    React.createElement("div", { className: "timeline" }, s.events.slice(0, 6).map((ev) => (React.createElement("button", { key: ev.seq, onClick: () => open(React.createElement(Detail, { title: '事件 #' + ev.seq, data: ev })) },
                        React.createElement("i", null),
                        React.createElement("strong", null, label(ev.topic)),
                        React.createElement("span", null, ev.name ||
                            ev.title ||
                            ev.reason ||
                            (ev.status && label(ev.status)) ||
                            short(ev.commit || ev.target)),
                        React.createElement("time", null, date(ev.created)))))))),
            React.createElement("div", { className: "stack" },
                React.createElement(Panel, { title: "\u5F85\u5BA1\u8FDB\u5EA6", action: React.createElement(B, { tone: "link", onClick: () => go('inbox') },
                        "\u67E5\u770B\u5168\u90E8 ",
                        React.createElement(Icon, { name: "right", size: 14 })) }, waiting.length ? (React.createElement("div", { className: "todos" }, waiting.slice(0, 4).map((d) => (React.createElement("button", { key: d.id, onClick: () => open(React.createElement(Decide, { d: d })) },
                    React.createElement("div", { className: "between" },
                        React.createElement(Tag, { tone: "amber" }, label(d.type)),
                        React.createElement(Icon, { name: "right", size: 15 })),
                    React.createElement("b", null, d.title),
                    React.createElement("small", null, d.type === 'inherit'
                        ? d.details.parents.length + ' 个来源需确认范围'
                        : d.details.device
                            ? d.details.device.toUpperCase() + ' · 最多 ' + d.details.max_count + ' 组参数'
                            : date(d.created))))))) : (React.createElement(Empty, { icon: "check", title: "\u6CA1\u6709\u5F85\u5904\u7406\u4E8B\u9879" }))),
                React.createElement(Panel, { title: "\u7814\u7A76\u8D77\u70B9", action: React.createElement(B, { tone: "link", onClick: () => run(async () => open(React.createElement(Detail, { title: "\u539F\u7248\u5B8C\u6574\u6027\u4E0E\u6765\u6E90\u6E05\u5355", data: await call('project.origin') }))) }, "\u6838\u5BF9\u6765\u6E90") },
                    React.createElement("div", { className: "padded" },
                        React.createElement(Pair, { k: "\u539F\u7248 O", v: p.original ? React.createElement(Stamp, { commit: p.original }) : '未设置' }),
                        React.createElement(Pair, { k: "\u590D\u73B0", v: React.createElement(Tag, { s: p.reproduction }) }),
                        p.paper && React.createElement("p", { className: "blockText" }, p.paper),
                        p.original && ['skipped', 'not_started', 'blocked'].includes(p.reproduction) && (React.createElement("div", { className: "actions" },
                            React.createElement(B, { onClick: () => confirm('准备复现分支', '从只读原版另建方案。完成准备后按当前规则调度实验。', () => act('reproduction.set', { revision: p.revision, status: 'prepare' }, '已有独立复现分支', () => go('graph'))) }, "\u51C6\u5907\u590D\u73B0"),
                            p.reproduction !== 'skipped' && (React.createElement(Submit, { tone: "link", onClick: () => act('reproduction.set', { revision: p.revision, status: 'skipped' }) }, "\u8DF3\u8FC7")))),
                        p.replication_result && React.createElement(Data, { title: "\u590D\u73B0\u56DE\u6267", data: p.replication_result }))),
                React.createElement(InfoGPU, null)))));
}
function Tree({ ideas, compact = false, select = null, selected = '' }) {
    const { s, p, go } = ui();
    const [collapsed, collapse] = state([]);
    const directions = Array.from(new Set(ideas.map((i) => i.direction)));
    const n = compact ? 232 : 235, step = compact ? 74 : 88;
    const locations = new Map();
    const heads = [], shown = [];
    let y = 24;
    const level = new Map(s.idea.map((x) => [x.id, 0]));
    const edges = [...s.edges];
    s.decision
        .filter((d) => d.type === 'inherit' && pending(d))
        .forEach((d) => d.details.parents.forEach((a) => edges.push({ parent: a.idea, child: d.subject, pending: true })));
    const parents = new Map();
    const descendants = new Map();
    const degree = new Map(level);
    for (const edge of edges) {
        if (!level.has(edge.parent) || !level.has(edge.child))
            continue;
        if (!parents.has(edge.child))
            parents.set(edge.child, []);
        parents.get(edge.child).push(edge);
        if (!descendants.has(edge.parent))
            descendants.set(edge.parent, []);
        descendants.get(edge.parent).push(edge.child);
        degree.set(edge.child, degree.get(edge.child) + 1);
    }
    const roots = Array.from(level.keys()).filter((key) => degree.get(key) === 0);
    for (let head = 0; head < roots.length; head++) {
        const key = roots[head];
        for (const child of descendants.get(key) || []) {
            level.set(child, Math.max(level.get(child), level.get(key) + 1));
            degree.set(child, degree.get(child) - 1);
            if (degree.get(child) === 0)
                roots.push(child);
        }
    }
    const max = Math.max(0, ...ideas.map((x) => level.get(x.id)));
    const start = compact ? 124 : 136;
    for (const dir of directions) {
        const list = ideas.filter((i) => i.direction === dir), hide = collapsed.includes(dir);
        heads.push({ dir, y, hide, len: list.length });
        y += 27;
        if (!hide) {
            const used = new Map();
            for (const i of list) {
                let l = level.get(i.id), offset = used.get(l) || 0;
                used.set(l, offset + 1);
                locations.set(i.id, { x: start + l * n, y: y + step * offset });
                shown.push(i);
            }
            y += Math.max(1, ...Array.from(used.values())) * step;
        }
        y += 8;
    }
    const total = y + 10, width = start + n * (max + 1) + 6;
    const startY = total / 2;
    const join = (x1, y1, x2, y2) => {
        let c = (x1 + x2) / 2;
        return 'M' + x1 + ' ' + y1 + ' C ' + c + ' ' + y1 + ' ' + c + ' ' + y2 + ' ' + x2 + ' ' + y2;
    };
    const goTo = (i) => (select ? select(i.id) : go('graph', i.id));
    return (React.createElement(React.Fragment, null,
        React.createElement("div", { className: 'treeView ' + (compact ? 'compact' : '') },
            React.createElement("div", { className: "treeInner", style: { height: total, minWidth: width } },
                React.createElement("svg", { width: width, height: total, className: "links" }, shown.map((i) => {
                    const b = locations.get(i.id);
                    const allParents = parents.get(i.id) || [];
                    const from = allParents.filter((e) => locations.has(e.parent));
                    if (!allParents.length)
                        return React.createElement("path", { key: 'o' + i.id, d: join(start - 49, startY, b.x, b.y + 29) });
                    return from.map((e) => {
                        let a = locations.get(e.parent);
                        return (React.createElement("path", { key: i.id + e.parent, d: join(a.x + n - 32, a.y + 29, b.x, b.y + 29), className: e.pending ? 'pending' : e.take.includes('code') ? 'code' : 'insight' }));
                    });
                })),
                React.createElement("div", { className: "rootNode", style: { top: startY - 27, left: 14, width: start - 58 } },
                    React.createElement(Icon, { name: "layers" }),
                    React.createElement("b", null, p.original ? '原版 O' : '起点')),
                heads.map((h) => (React.createElement("button", { key: h.dir, className: "dir", style: { left: start, top: h.y }, onClick: () => collapse(h.hide ? collapsed.filter((x) => x !== h.dir) : [...collapsed, h.dir]) },
                    React.createElement(Icon, { name: h.hide ? 'right' : 'down', size: 12 }),
                    h.dir,
                    " ",
                    React.createElement("small", null, h.len)))),
                shown.map((i) => {
                    let loc = locations.get(i.id), v = s.variant.filter((x) => x.idea === i.id).length;
                    return (React.createElement("button", { key: i.id, title: i.name, style: { left: loc.x, top: loc.y, width: n - 32 }, className: 'node ' +
                            (i.status === 'pending' ? 'waiting ' : '') +
                            (selected === i.id ? 'picked' : ''), onClick: () => goTo(i) },
                        React.createElement("span", null,
                            React.createElement("code", null,
                                "I",
                                i.number),
                            React.createElement("strong", null, i.name)),
                        React.createElement("small", null,
                            React.createElement("i", { className: 'led ' + (i.status === 'active' ? 'ok' : i.status === 'pending' ? 'warn' : '') }),
                            label(i.status),
                            v ? ' · ' + v + ' 个方案' : '')));
                }))),
        React.createElement("div", { className: "legend" },
            React.createElement("span", null,
                React.createElement("i", null),
                "\u6D3E\u751F"),
            React.createElement("span", null,
                React.createElement("i", { className: "dash" }),
                "\u5F85\u5BA1\u6279"),
            React.createElement("span", null,
                React.createElement("i", { className: "greenLine" }),
                "\u7EE7\u627F\u4EE3\u7801"),
            React.createElement("span", null,
                React.createElement("i", { className: "blueLine" }),
                "\u7EE7\u627F\u8D44\u6599"))));
}
function Graph() {
    const { s, open, focus } = ui(), [which, set] = state(focus || s.idea[0]?.id || ''), [q, query] = state(''), [dir, group] = state('');
    effect(() => {
        if (focus)
            set(focus);
    }, [focus]);
    const list = s.idea.filter((i) => (!dir || i.direction === dir) &&
        ('I' + i.number + ' ' + i.id + ' ' + i.name + ' ' + i.goal)
            .toLowerCase()
            .includes(q.trim().toLowerCase()));
    const current = named(list, which) || list[0];
    return (React.createElement(React.Fragment, null,
        React.createElement(Head, { title: "\u60F3\u6CD5\u6F14\u5316", sub: "\u7BA1\u7406\u72B6\u6001\u3001\u6267\u884C\u8FDB\u5EA6\u4E0E\u79D1\u7814\u7ED3\u8BBA\u5206\u522B\u8BB0\u5F55\u3002" },
            React.createElement(B, { icon: "graph", onClick: () => open(React.createElement(IdeaForm, { derive: true })), disabled: !s.idea.length }, "\u591A\u7236\u6D3E\u751F"),
            React.createElement(B, { tone: "primary", icon: "plus", onClick: () => open(React.createElement(IdeaForm, null)) }, "\u65B0\u5EFA\u60F3\u6CD5")),
        React.createElement("div", { className: "columns split" },
            React.createElement(Panel, { title: "\u9879\u76EE\u5173\u7CFB\u56FE", action: React.createElement("div", { className: "row" },
                    React.createElement("input", { className: "narrow", value: q, placeholder: "\u641C\u7D22\u7F16\u53F7\u6216\u5173\u952E\u8BCD", onChange: (e) => query(e.target.value) }),
                    React.createElement(Select, { value: dir, set: group, options: [['', '全部方向'], ...Array.from(new Set(s.idea.map((x) => x.direction)))] })) }, current ? (React.createElement(Tree, { ideas: list, selected: current.id, select: set })) : (React.createElement(Empty, { title: q ? '没有匹配的想法' : '从你的研究问题开始', icon: "graph" },
                React.createElement(B, { tone: "primary", onClick: () => open(React.createElement(IdeaForm, null)) }, "\u63D0\u51FA\u60F3\u6CD5")))),
            React.createElement("div", { className: "stack" }, current ? (React.createElement(IdeaDetail, { key: current.id, i: current })) : (React.createElement(Panel, { title: "\u7814\u7A76\u8282\u70B9" },
                React.createElement(Empty, { title: "\u8BF7\u9009\u62E9\u6216\u521B\u5EFA\u60F3\u6CD5", icon: "bulb" })))))));
}
function IdeaForm({ derive = false, promote = null, initial = null }) {
    const { s, act, go, call, run } = ui();
    const [f, set, bind] = useForm({
        name: promote?.name || '',
        goal: '',
        direction: initial?.direction || '',
        paragraphs: '',
        guidance: '',
        constraints: '',
        acceptance: '',
    });
    const [selected, setParents] = state(initial ? { [initial.id]: '' } : {});
    const [versions, setVersions] = state({});
    const [pinned, setPinned] = state({});
    const chooseSource = (idea, id) => {
        setParents((prev) => ({ ...prev, [idea]: id }));
        if (!id)
            return;
        setPinned((prev) => ({ ...prev, [id]: named(s.variant, id).commit }));
        run(async () => {
            const meta = await call('variant.diff', { id });
            setVersions((prev) => ({ ...prev, [id]: meta.versions }));
        });
    };
    const save = async () => {
        const parents = Object.keys(selected).map((id) => {
            const v = named(s.variant, selected[id]);
            return { idea: id, variant: v?.id, commit: v ? pinned[v.id] || v.commit : undefined };
        });
        const a = { ...f, paragraphs: f.paragraphs.split(/\n\s*\n/).filter((x) => x.trim()), parents };
        if (promote)
            await act('variant.promote', {
                name: f.name,
                goal: f.goal,
                paragraphs: a.paragraphs,
                id: promote.id,
                revision: promote.revision,
            }, '已提交提升提案', () => go('inbox'));
        else
            await act('idea.propose', a, parents.length ? '继承提案待审批' : '已保存研究原文', (x) => go(parents.length ? 'inbox' : 'graph', x.id));
    };
    return (React.createElement(Dialog, { title: promote ? '提升方案为子想法' : derive ? '提交继承提案' : '提出研究想法', wide: true, actions: React.createElement(Submit, { onClick: save, disabled: !f.name.trim() ||
                !f.goal.trim() ||
                (!promote && !f.paragraphs.trim()) ||
                (derive && Object.keys(selected).length === 0) }, derive || promote ? '提交审批' : '创建并激活') },
        React.createElement("div", { className: "form2" },
            React.createElement(FieldInput, { title: "\u60F3\u6CD5\u6807\u9898", ...bind('name'), maxLength: 100 }),
            !promote && React.createElement(FieldInput, { title: "\u7814\u7A76\u65B9\u5411", ...bind('direction'), placeholder: "\u4F8B\u5982\uFF0C\u51E0\u4F55\u5904\u7406" })),
        React.createElement(FieldInput, { title: "\u7814\u7A76\u76EE\u6807", ...bind('goal'), placeholder: "\u8981\u9A8C\u8BC1\u7684\u5047\u8BBE\u4E0E\u9884\u671F\u53D8\u5316" }),
        React.createElement(FieldInput, { title: "\u539F\u6587", ...bind('paragraphs'), area: 4, placeholder: "\u6309\u539F\u610F\u8F93\u5165\uFF0C\u53EF\u7528\u7A7A\u884C\u5206\u6BB5\u3002", hint: promote ? '留空时将保存提升来源。' : '保留输入文本，可在后续追加。' }),
        !promote && (React.createElement(React.Fragment, null,
            React.createElement("div", { className: "form2" },
                React.createElement(FieldInput, { title: "\u5F15\u5BFC\u4E0E\u504F\u597D", ...bind('guidance'), area: 2, placeholder: "\u4F18\u5148\u8003\u8651\u66F2\u7387\uFF0C\u53EF\u53E6\u627E\u65B9\u6CD5" }),
                React.createElement(FieldInput, { title: "\u786C\u7EA6\u675F", ...bind('constraints'), area: 2, placeholder: "\u7981\u6B62\u6539\u53D8\u6570\u636E\u5212\u5206" })),
            React.createElement(FieldInput, { title: "\u9A8C\u6536\u6761\u4EF6", ...bind('acceptance'), placeholder: "\u8BC4\u4EF7\u8303\u56F4\u3001\u5BF9\u7167\u6761\u4EF6\u4E0E\u5224\u65AD\u6807\u51C6" }))),
        derive && (React.createElement(React.Fragment, null,
            React.createElement(Note, null, "\u5148\u9009\u6765\u6E90\u5FEB\u7167\uFF0C\u7EE7\u627F\u5185\u5BB9\u5C06\u5728\u5BA1\u6279\u65F6\u9010\u9879\u786E\u8BA4\u3002\u5BA1\u6279\u524D\u4E0D\u521B\u5EFA\u878D\u5408\u76EE\u5F55\u3002"),
            s.idea
                .filter((i) => i.status !== 'pending')
                .map((i) => (React.createElement("div", { className: "between", key: i.id },
                React.createElement(Check, { value: i.id in selected, set: (v) => {
                        const z = { ...selected };
                        if (v)
                            z[i.id] = '';
                        else
                            delete z[i.id];
                        setParents(z);
                    } },
                    "I",
                    i.number,
                    " \u00B7 ",
                    i.name),
                i.id in selected && (React.createElement(Select, { value: selected[i.id], set: (v) => chooseSource(i.id, v), options: [
                        ['', '仅资料快照'],
                        ...s.variant
                            .filter((v) => v.idea === i.id)
                            .map((v) => [v.id, v.name + ' · ' + short(v.commit)]),
                    ] })),
                selected[i.id] && versions[selected[i.id]] && (React.createElement(Select, { title: "\u51BB\u7ED3\u7248\u672C", value: pinned[selected[i.id]], set: (commit) => setPinned((prev) => ({ ...prev, [selected[i.id]]: commit })), options: versions[selected[i.id]].map((commit) => [
                        commit,
                        short(commit) +
                            (named(s.variant, selected[i.id]).commit === commit ? ' · 当前' : ' · 历史'),
                    ]) }))))))),
        promote && (React.createElement(Note, null,
            "\u5C06\u51BB\u7ED3 ",
            promote.name,
            " \u7684\u63D0\u4EA4 ",
            short(promote.commit),
            "\uFF0C\u539F\u65B9\u6848\u53CA\u5386\u53F2\u5B9E\u9A8C\u7EE7\u7EED\u4FDD\u7559\u3002"))));
}
function IdeaDetail({ i }) {
    const { s, p, open, go, act, call, run } = ui();
    const [sel, pick] = state(''), vars = s.variant.filter((v) => v.idea === i.id), v = named(vars, sel) || vars[0];
    const binding = s.binding.find((x) => x.idea === i.id && x.active);
    const disabled = i.status !== 'active';
    return (React.createElement(React.Fragment, null,
        React.createElement(Panel, { title: React.createElement(React.Fragment, null,
                React.createElement("code", null,
                    "I",
                    i.number),
                " ",
                i.name), action: React.createElement(Tool, { icon: "edit", title: "\u8865\u5145\u539F\u6587\u4E0E\u7BA1\u7406\u72B6\u6001", disabled: i.status === 'pending', onClick: () => open(React.createElement(EditIdea, { i: i })) }) },
            React.createElement("div", { className: "padded detailStack" },
                React.createElement("div", { className: "tags" },
                    React.createElement(Tag, { s: i.status }),
                    React.createElement(Tag, { tone: "blue" }, Object.entries(i.execution)
                        .map(([k, n]) => n + ' ' + k)
                        .join(' · ')),
                    React.createElement(Tag, null, i.conclusion)),
                React.createElement("p", { className: "prominent" }, i.goal),
                s.t3.desktop && (React.createElement("div", { className: "actions" },
                    React.createElement(DesktopLink, { idea: i }),
                    i.status === 'draft' &&
                        (s.decision.some((d) => d.type === 'activation' &&
                            d.idea === i.id &&
                            d.subject_rev === i.revision &&
                            pending(d)) ? (React.createElement(B, { icon: "inbox", onClick: () => go('inbox') }, "\u6FC0\u6D3B\u7533\u8BF7\u5F85\u5BA1")) : (React.createElement(B, { icon: "inbox", onClick: () => act('review.request', { kind: 'activation', params: { id: i.id, revision: i.revision } }, '激活申请已发至 T3，批准后可创建方案') }, "\u7533\u8BF7\u6FC0\u6D3B\u8349\u7A3F"))))),
                React.createElement("details", { open: true },
                    React.createElement("summary", null,
                        "\u539F\u6587\u4E0E\u8FB9\u754C \u00B7 ",
                        i.paragraphs.length,
                        " \u6BB5"),
                    React.createElement("div", { className: "paragraphs" }, i.paragraphs.map((x, j) => (React.createElement("p", { key: j }, x.text)))),
                    React.createElement(Pair, { k: "\u504F\u597D", v: i.guidance || '未指定' }),
                    React.createElement(Pair, { k: "\u786C\u7EA6\u675F", v: i.constraints || '未指定' }),
                    React.createElement(Pair, { k: "\u9A8C\u6536", v: i.acceptance || '未指定' })),
                s.edges
                    .filter((x) => x.child === i.id)
                    .map((e) => (React.createElement(Pair, { key: e.id, k: '来自 ' + lookup(s.idea, e.parent), v: e.take.map(label).join('、') }))),
                s.edges.some((e) => e.child === i.id) && (React.createElement(B, { icon: "link", onClick: () => run(async () => open(React.createElement(Detail, { title: "\u5DF2\u6279\u51C6\u7684\u7EE7\u627F\u6750\u6599", data: await call('inherited', { idea: i.id }) }))) }, "\u6838\u5BF9\u7EE7\u627F\u6750\u6599")),
                i.status === 'pending' ? (React.createElement(B, { tone: "primary", onClick: () => go('inbox') }, "\u67E5\u770B\u5F85\u5BA1\u8FDB\u5EA6")) : (React.createElement("div", { className: "actions" },
                    React.createElement(B, { icon: "graph", onClick: () => open(React.createElement(IdeaForm, { derive: true, initial: i })) }, "\u6D3E\u751F"),
                    React.createElement(B, { icon: "edit", onClick: () => open(React.createElement(Conclusion, { i: i })) }, "\u8BB0\u5F55\u7ED3\u8BBA"))))),
        React.createElement(Panel, { title: '独立方案 · ' + vars.length, action: React.createElement(B, { icon: "plus", disabled: disabled, onClick: () => open(React.createElement(VariantForm, { i: i })) }, "\u65B0\u65B9\u6848") }, v ? (React.createElement("div", { className: "padded detailStack" },
            React.createElement(Select, { options: vars.map((x) => [x.id, x.name + ' · ' + short(x.commit)]), value: v.id, set: pick }),
            React.createElement(Pair, { k: "\u63D0\u4EA4", v: React.createElement(Stamp, { commit: v.commit }) }),
            React.createElement(Pair, { k: "\u5DE5\u4F5C\u533A", v: React.createElement("code", null, v.path) }),
            v.conflicts?.length > 0 && React.createElement(Note, { tone: "warn" }, v.conflicts.join('；')),
            React.createElement("div", { className: "actions" },
                React.createElement(B, { icon: "edit", onClick: () => open(React.createElement(EditCode, { v: v })) }, "\u4EE3\u7801\u4E0E\u7248\u672C"),
                React.createElement(B, { disabled: disabled, onClick: () => open(React.createElement(IdeaForm, { promote: v })) }, "\u63D0\u5347\u65B9\u6848"),
                React.createElement(B, { tone: "primary", icon: "plus", disabled: disabled || v.status === 'conflict', onClick: () => open(React.createElement(RoundForm, { v: v })) }, "\u5B9E\u9A8C\u8F6E\u6B21")))) : (React.createElement(Empty, { icon: "layers", title: "\u6682\u65E0\u72EC\u7ACB\u65B9\u6848", sub: disabled ? '激活后可派生工作区' : '从原版或自建起点独立检出。' }))),
        React.createElement(Panel, { title: "T3 \u4E3B\u4F1A\u8BDD", action: React.createElement(B, { icon: "link", onClick: () => open(React.createElement(Connect, { i: i, v: v })) }, binding ? '管理关联' : '关联 T3') },
            React.createElement("div", { className: "padded detailStack" },
                React.createElement("p", null, binding
                    ? (binding.mode === 't3' ? 'T3 已关联 · ' : '旧版关联 · ') + short(binding.thread)
                    : s.t3.desktop
                        ? '首次创建会自动关联。换绑或恢复需你确认。'
                        : '在主会话中通过研序 MCP 申请关联。'),
                React.createElement("div", { className: "actions" },
                    React.createElement(B, { onClick: () => run(async () => open(React.createElement(Detail, { title: "\u6309\u9700\u4E0A\u4E0B\u6587", data: await call('context.get', { idea: i.id, variant: v?.id }) }))) }, "\u67E5\u770B\u4E0A\u4E0B\u6587"),
                    React.createElement("a", { className: "button", href: exportLink(p.id, i.id) },
                        React.createElement(Icon, { name: "download" }),
                        "\u4EA4\u63A5\u5305"),
                    React.createElement(B, { onClick: () => open(React.createElement(Memo, { i: i })) }, "\u7814\u7A76\u8BB0\u5FC6"))))));
}
function EditIdea({ i }) {
    const { act } = ui(), [f, set, b] = useForm({
        status: i.status,
        guidance: i.guidance,
        constraints: i.constraints,
        acceptance: i.acceptance,
        direction: i.direction,
    }), [text, change] = state('');
    return (React.createElement(Dialog, { title: "\u8865\u5145\u539F\u6587\u4E0E\u7BA1\u7406\u72B6\u6001", actions: React.createElement(Submit, { onClick: () => f.status === 'active' && i.status !== 'active'
                ? act('review.request', { kind: 'activation', params: { id: i.id, revision: i.revision } }, '已提交恢复申请')
                : act('idea.extend', {
                    ...f,
                    status: f.status === i.status ? undefined : f.status,
                    id: i.id,
                    revision: i.revision,
                    ...(text.trim() ? { paragraphs: [text] } : {}),
                }) }, "\u4FDD\u5B58") },
        React.createElement(Select, { title: "\u7BA1\u7406\u72B6\u6001", ...b('status'), options: ['active', 'draft', 'shelved', 'archived'] }),
        f.status === 'active' && i.status !== 'active' && (React.createElement(Note, null, "\u672C\u6B21\u53EA\u63D0\u4EA4\u6062\u590D\u7533\u8BF7\uFF0C\u5176\u4ED6\u4FEE\u6539\u8BF7\u5728\u6062\u590D\u540E\u53E6\u884C\u4FDD\u5B58\u3002")),
        React.createElement(FieldInput, { title: "\u65B9\u5411", ...b('direction') }),
        React.createElement(FieldInput, { title: "\u8FFD\u52A0\u539F\u6587", area: 3, value: text, set: change, hint: "\u539F\u6709\u8BB0\u5F55\u4FDD\u6301\u4E0D\u53D8\u3002" }),
        React.createElement(FieldInput, { title: "\u504F\u597D", ...b('guidance') }),
        React.createElement(FieldInput, { title: "\u786C\u7EA6\u675F", ...b('constraints') }),
        React.createElement(FieldInput, { title: "\u9A8C\u6536\u6761\u4EF6", ...b('acceptance') })));
}
function Conclusion({ i }) {
    const { s, act } = ui(), [f, set, b] = useForm({ conclusion: '结论不确定', scope: '', evidence: [] });
    const options = [...s.task, ...s.memory]
        .filter((x) => x.idea === i.id)
        .map((x) => [x.id, (x.name || x.text.slice(0, 34)) + ' · ' + short(x.id)]);
    return (React.createElement(Dialog, { title: "\u767B\u8BB0\u79D1\u7814\u7ED3\u8BBA", actions: React.createElement(Submit, { disabled: !f.evidence.length || !f.scope, onClick: () => act('idea.extend', { ...f, id: i.id, revision: i.revision }) }, "\u4FDD\u5B58\u7ED3\u8BBA") },
        React.createElement(Select, { title: "\u7ED3\u8BBA", ...b('conclusion'), options: ['尚未验证', '初步有效', '部分有效', '已验证有效', '当前证据不支持', '结论不确定'] }),
        React.createElement(FieldInput, { title: "\u9002\u7528\u6570\u636E\u8303\u56F4\u4E0E\u4F9D\u636E", area: 3, ...b('scope') }),
        React.createElement("h3", null, "\u9009\u62E9\u8BC1\u636E"),
        React.createElement(Groups, { items: options, values: f.evidence, set: (v) => set('evidence', v) }),
        !options.length && React.createElement(Note, null, "\u8BF7\u5148\u5B8C\u6210\u5B9E\u9A8C\uFF0C\u6216\u8FFD\u52A0\u6709\u6765\u6E90\u7684\u7814\u7A76\u8BB0\u5FC6\u3002")));
}
function Memo({ i }) {
    const { s, act } = ui(), [f, set, b] = useForm({ category: 'hypothesis', text: '', sources: [] });
    const entries = s.memory.filter((m) => m.idea === i.id);
    const opts = [...entries, ...s.task.filter((x) => x.idea === i.id)].map((x) => [
        x.id,
        (x.text || x.name).slice(0, 50) + ' · ' + short(x.id),
    ]);
    return (React.createElement(Dialog, { title: "\u7814\u7A76\u8BB0\u5FC6", sub: '事件截至 #' + s.cursor + ' · 更正会追加新记录', actions: React.createElement(Submit, { disabled: !f.text, onClick: () => act('memory.add', { ...f, idea: i.id }) }, "\u8FFD\u52A0\u8BB0\u5FC6") },
        entries.map((m) => (React.createElement(Data, { key: m.id, title: m.category + ' · ' + m.text.slice(0, 46), data: m }))),
        React.createElement(Select, { title: "\u7C7B\u578B", ...b('category'), options: [
                ['hypothesis', '假设'],
                ['summary', '摘要'],
                ['failure', '失败经验'],
                ['correction', '更正'],
                ['review', '评审意见'],
            ] }),
        React.createElement(FieldInput, { title: "\u5185\u5BB9", area: 3, ...b('text') }),
        React.createElement(Groups, { items: [[i.id, '想法原文'], ...opts], values: f.sources, set: (v) => set('sources', v) })));
}
function VariantForm({ i }) {
    const { s, act } = ui(), [name, set] = state(''), [src, choose] = state('');
    const options = s.variant.filter((x) => x.idea === i.id);
    return (React.createElement(Dialog, { title: "\u6D3E\u751F\u72EC\u7ACB\u65B9\u6848", actions: React.createElement(Submit, { disabled: !name, onClick: () => act('variant.create', {
                idea: i.id,
                revision: i.revision,
                name,
                from_variant: src,
                commit: named(options, src)?.commit,
            }, '已创建独立工作区') }, "\u521B\u5EFA\u65B9\u6848") },
        React.createElement(FieldInput, { title: "\u65B9\u6848\u540D", value: name, set: set }),
        React.createElement(Select, { title: "\u6765\u6E90", value: src, set: choose, options: [
                ['', '当前想法的起点'],
                ...options.map((x) => [x.id, x.name + ' · ' + short(x.commit)]),
            ] }),
        React.createElement(Note, null, "\u6BCF\u4F4D\u5199\u5165\u8005\u4F7F\u7528\u72EC\u7ACB\u65B9\u6848\u3002\u5408\u5E76\u524D\u4E0D\u4F1A\u66F4\u6539\u5176\u4ED6\u65B9\u6848\u7684\u6587\u4EF6\u3002")));
}
function EditCode({ v }) {
    const { call, act, run } = ui(), [meta, info] = state(null), [file, path] = state(''), [body, code] = state(''), [why, reason] = state(''), [readOnly, lock] = state(false);
    effect(() => {
        run(async () => info(await call('variant.diff', { id: v.id })));
    }, []);
    const load = async (name) => {
        path(name);
        if (!name) {
            code('');
            lock(false);
            return;
        }
        const z = await call('variant.diff', { id: v.id, file: name });
        code(z.content);
        lock(z.remaining > 0);
    };
    return (React.createElement(Dialog, { wide: true, title: v.name + ' · 代码与版本', sub: '当前提交 ' + v.commit, actions: React.createElement(React.Fragment, null,
            React.createElement(Submit, { tone: "", disabled: !why, onClick: () => act('variant.save', { id: v.id, revision: v.revision, reason: why }, '已核对工作区并保存变更') }, "\u767B\u8BB0\u672C\u5730\u6539\u52A8"),
            React.createElement(Submit, { disabled: !why || !file || readOnly || !body, onClick: () => act('variant.save', { id: v.id, revision: v.revision, reason: why, changes: { [file]: body } }, '检查点已保存') }, "\u63D0\u4EA4\u6B64\u6587\u4EF6")) }, meta && (React.createElement(React.Fragment, null,
        React.createElement(Data, { title: '相对起点的变更 · ' + meta.files.length + ' 个文件', data: { files: meta.files, versions: meta.versions } }),
        React.createElement("div", { className: "form2" },
            React.createElement(Select, { title: "\u73B0\u6709\u6587\u4EF6", options: [['', '新建文件'], ...meta.all], value: meta.all.includes(file) ? file : '', set: (v) => run(() => load(v)) }),
            React.createElement(FieldInput, { title: "\u9879\u76EE\u5185\u6587\u4EF6\u540D", value: file, set: path, disabled: readOnly, placeholder: "main.py" })),
        React.createElement(FieldInput, { title: "UTF-8 \u6587\u4EF6\u5185\u5BB9", area: 12, className: "editor", value: body, set: code, disabled: readOnly }),
        readOnly && (React.createElement(Note, { tone: "warn" }, "\u8BE5\u6587\u4EF6\u8D85\u8FC7 16,000 \u5B57\u7B26\uFF0C\u4EC5\u5C55\u793A\u5F00\u5934\u3002\u8BF7\u5728\u72EC\u7ACB\u76EE\u5F55\u5B8C\u6210\u4FEE\u6539\u540E\u767B\u8BB0\u3002")),
        React.createElement(FieldInput, { title: "\u4FEE\u6539\u539F\u56E0", value: why, set: reason, hint: "\u767B\u8BB0\u672C\u5730\u6539\u52A8\u4F1A\u6838\u5BF9\u5F53\u524D\u65B9\u6848\u5185\u6240\u6709\u6587\u4EF6\uFF0C\u5305\u542B\u88AB Git \u5FFD\u7565\u7684\u914D\u7F6E\u3002" })))));
}
const takeNames = {
    idea: '思路',
    code: '代码',
    failures: '失败经验',
    references: '文献与笔记',
    theory: '理论',
    summary: '对话摘要',
    environment: '环境',
    experiment: '实验',
    weights: '权重',
};
function Ask() {
    const { s, act } = ui(), [f, set, b] = useForm({ idea: '', title: '', context: '', options: '', recommendation: '' });
    return (React.createElement(Dialog, { title: "\u8BB0\u5F55\u5F85\u8BA8\u8BBA\u95EE\u9898", actions: React.createElement(Submit, { disabled: !f.title || !f.context, onClick: () => act('question.ask', f) }, "\u4FDD\u5B58\u95EE\u9898") },
        React.createElement(Select, { title: "\u76F8\u5173\u60F3\u6CD5", ...b('idea'), options: [['', '项目整体'], ...s.idea.map((i) => [i.id, i.name])] }),
        React.createElement(FieldInput, { title: "\u95EE\u9898", ...b('title') }),
        React.createElement(FieldInput, { title: "\u80CC\u666F\u4E0E\u5F71\u54CD", ...b('context'), area: 3 }),
        React.createElement(FieldInput, { title: "\u9009\u9879", ...b('options') }),
        React.createElement(FieldInput, { title: "\u5EFA\u8BAE\u4E0E\u7406\u7531", ...b('recommendation') })));
}
function outputSize(n) {
    const units = ['B', 'KiB', 'MiB', 'GiB', 'TiB'];
    let unit = 0;
    while (n >= 1024 && unit < units.length - 1) {
        n /= 1024;
        unit++;
    }
    return n.toLocaleString('zh-CN', { maximumFractionDigits: 2 }) + ' ' + units[unit];
}
function NewReconstruction({ group = null }) {
    const { s, act, open, go } = ui();
    const choices = s.idea.filter((i) => i.status === 'active');
    const [form, , bind] = useForm({
        idea: group?.idea || choices[0]?.id || '',
        model: '',
        dataset: '',
        split: '',
        version: '',
    });
    const allowed = choices.some((i) => i.id === form.idea);
    const create = () => act('reconstruction.prepare', group ? { idea: group.idea, series: group.series, version: form.version } : form, '已分配独立空目录', (item) => open(React.createElement(OutputLocation, { item: item })));
    return (React.createElement(Dialog, { title: group ? '分配下一版目录' : '新建重建组', sub: "\u6BCF\u4E2A\u7248\u672C\u5355\u72EC\u5199\u5165\u3002\u540C\u4E00\u7EC4\u7684\u5404\u7248\u7ED3\u679C\u624D\u4F1A\u4E92\u76F8\u66FF\u6362\u3002", actions: allowed ? (React.createElement(Submit, { disabled: !group && !(form.model.trim() && form.dataset.trim() && form.split.trim()), onClick: create }, "\u5206\u914D\u8F93\u51FA\u76EE\u5F55")) : (React.createElement(B, { onClick: () => go('graph') }, "\u67E5\u770B\u60F3\u6CD5")) }, !allowed ? (React.createElement(Note, null, "\u8BF7\u5148\u5728\u6F14\u5316\u56FE\u4E2D\u521B\u5EFA\u6216\u6FC0\u6D3B\u5BF9\u5E94\u7684 Idea\u3002")) : (React.createElement(React.Fragment, null,
        group ? (React.createElement("div", { className: "source" },
            React.createElement(Pair, { k: "Idea", v: lookup(s.idea, group.idea) }),
            React.createElement(Pair, { k: "\u6A21\u578B\u7EC4", v: group.model }),
            React.createElement(Pair, { k: "\u6570\u636E\u96C6\u4E0E\u5212\u5206", v: group.dataset + ' · ' + group.split }))) : (React.createElement(React.Fragment, null,
            React.createElement(Select, { title: "\u6240\u5C5E Idea", ...bind('idea'), options: choices.map((i) => [i.id, i.name]) }),
            React.createElement(FieldInput, { title: "\u6A21\u578B\u7EC4", ...bind('model'), maxLength: 96, placeholder: "\u4F8B\u5982 \u5BA4\u5185\u70B9\u4E91\u8865\u5168" }),
            React.createElement("div", { className: "form2" },
                React.createElement(FieldInput, { title: "\u6570\u636E\u96C6", ...bind('dataset'), maxLength: 96, placeholder: "\u4F8B\u5982 S3DIS" }),
                React.createElement(FieldInput, { title: "\u8BC4\u4EF7\u5212\u5206", ...bind('split'), maxLength: 96, placeholder: "\u4F8B\u5982 Area 5" })))),
        React.createElement(FieldInput, { title: "\u7248\u672C\u540D\uFF08\u53EF\u9009\uFF09", ...bind('version'), maxLength: 96, placeholder: "\u9ED8\u8BA4\u6309\u5206\u914D\u987A\u5E8F\u547D\u540D\u4E3A V1\u3001V2\u2026" }),
        React.createElement(Note, null, "\u8FD9\u91CC\u53EA\u521B\u5EFA\u7A7A\u76EE\u5F55\uFF0C\u4E0D\u4F1A\u8FD0\u884C\u6A21\u578B\u3002\u786E\u8BA4\u65B0\u7248\u53EF\u7528\u524D\u4F1A\u540C\u65F6\u4FDD\u5B58\u4E24\u7248\u7ED3\u679C\uFF0C\u8BF7\u9884\u7559\u8DB3\u591F\u7A7A\u95F4\u3002")))));
}
function OutputLocation({ item }) {
    const { s } = ui();
    const v = named(s.reconstruction, item.id) || item;
    const [os, setOS] = state(v.local.windows ? 'win' : 'linux');
    const win = os === 'win';
    const path = win ? v.local.windows : v.local.output;
    const helper = win ? v.local.windows_helper : v.local.helper;
    const quote = (x) => "'" + x.replaceAll("'", win ? "''" : "'\\''") + "'";
    const python = win ? 'python.exe' : 'python3';
    const command = python +
        ' ' +
        quote(helper) +
        ' --output ' +
        quote(path) +
        ' -- ' +
        python +
        " infer.py --output '{output}'";
    return (React.createElement(Dialog, { title: v.version + ' · 输出目录', sub: v.model + ' / ' + v.dataset + ' / ' + v.split, wide: true },
        v.local.windows && s.platform !== 'windows' && (React.createElement(Switch, { value: os, set: setOS, items: [
                ['win', 'Windows'],
                ['linux', 'WSL'],
            ] })),
        React.createElement("div", { className: "between" },
            React.createElement("h3", null, "\u672C\u7248\u4E13\u7528\u76EE\u5F55"),
            React.createElement(Copy, { text: path })),
        React.createElement(Code, { data: path }),
        React.createElement("p", null, win
            ? '复制路径到资源管理器的地址栏，或在本机点云查看器中打开。'
            : '在 WSL 中可直接使用此目录。'),
        v.status === 'waiting' && !v.task && (React.createElement(React.Fragment, null,
            React.createElement("div", { className: "between" },
                React.createElement("h3", null,
                    win ? 'PowerShell' : 'WSL',
                    " \u547D\u4EE4\u793A\u4F8B"),
                React.createElement(Copy, { text: command })),
            React.createElement(Code, { data: command }),
            React.createElement("p", null,
                "\u5728\u6A21\u578B\u73AF\u5883\u4E2D\u628A\u7B2C\u4E8C\u4E2A Python \u547D\u4EE4\u6362\u6210\u4F60\u7684\u63A8\u7406\u547D\u4EE4\u3002\u4FDD\u7559 ",
                '{output}',
                ' ',
                "\u4F5C\u4E3A\u8F93\u51FA\u53C2\u6570\uFF0C\u6216\u5728\u811A\u672C\u4E2D\u8BFB\u53D6\u73AF\u5883\u53D8\u91CF YANXU_OUTPUT_DIR\u3002"),
            React.createElement(Note, null, "\u53EA\u5411\u7A7A\u76EE\u5F55\u5199\u5165\u8FD9\u6B21\u7528\u4E8E\u770B\u6548\u679C\u7684\u7ED3\u679C\u3002\u8FD0\u884C\u6210\u529F\u540E\u81EA\u52A8\u6838\u9A8C\u6587\u4EF6\u5E76\u53D1\u8D77 T3 \u9A8C\u6536\u3002\u76F4\u63A5\u590D\u5236\u6587\u4EF6\u4E0D\u4F1A\u89E6\u53D1\u6E05\u7406\u3002"),
            item.remaining != null && React.createElement(Pair, { k: "\u5206\u914D\u65F6\u9884\u7B97\u5269\u4F59", v: outputSize(item.remaining) })))));
}
function OutputFiles({ item }) {
    const { s, call, open, p, run } = ui();
    const v = named(s.reconstruction, item.id) || item;
    const [page, change] = state({ items: [], total: 0, offset: 0 });
    const [selected, select] = state(null);
    const [imageError, fail] = state(false);
    const available = ['current', 'ready', 'blocked'].includes(v.status);
    const load = async (offset) => {
        const result = await call('reconstruction.files', { id: item.id, offset });
        change({ ...result, offset });
        select(null);
        fail(false);
    };
    effect(() => {
        load(0).catch(() => fail(true));
    }, [item.id]);
    const imgURL = '/api/reconstruction/image?' +
        new URLSearchParams({
            project: p.id,
            id: v.id,
            index: String(selected),
        });
    return (React.createElement(Dialog, { title: v.version + ' · ' + v.count + ' 个文件', sub: v.model + ' · ' + outputSize(v.bytes), wide: true },
        available ? (React.createElement("div", { className: "between" },
            React.createElement("p", null, "\u53EF\u9884\u89C8 16 MiB \u4EE5\u5185\u7684 PNG\u3001JPEG\u3001WebP\u3002\u70B9\u4E91\u8BF7\u7528\u672C\u673A\u67E5\u770B\u5668\u6253\u5F00\u3002"),
            React.createElement(B, { onClick: () => open(React.createElement(OutputLocation, { item: v })) }, "\u6253\u5F00\u65B9\u5F0F"))) : (React.createElement(Note, null, "\u8FD9\u91CC\u4FDD\u7559\u767B\u8BB0\u65F6\u7684\u6587\u4EF6\u6E05\u5355\u548C\u6458\u8981\u3002")),
        imageError && React.createElement(Note, { tone: "warn" }, "\u65E0\u6CD5\u8BFB\u53D6\u6216\u6587\u4EF6\u5DF2\u53D8\u5316\uFF0C\u8BF7\u6838\u5BF9\u672C\u7248\u76EE\u5F55\u3002"),
        available && selected !== null && !imageError && (React.createElement("figure", { className: "yxOutputPreview" },
            React.createElement("img", { key: imgURL, src: imgURL, alt: page.items[selected - page.offset]?.path, onError: () => fail(true) }),
            React.createElement("figcaption", null, page.items[selected - page.offset]?.path))),
        React.createElement("div", { className: "list" }, page.items.map((file, index) => (React.createElement("div", { key: file.path },
            React.createElement("div", { className: "grow" },
                React.createElement("b", null, file.path),
                React.createElement("p", null,
                    outputSize(file.bytes),
                    " \u00B7 SHA-256 ",
                    file.sha256.slice(0, 12),
                    "\u2026")),
            available && file.bytes <= 16 * 1024 * 1024 && /\.(png|jpe?g|webp)$/i.test(file.path) && (React.createElement(B, { onClick: () => {
                    select(page.offset + index);
                    fail(false);
                } }, "\u9884\u89C8")),
            available && (React.createElement(Copy, { text: v.local.windows
                    ? v.local.windows + '\\' + file.path.replaceAll('/', '\\')
                    : v.local.output + '/' + file.path })))))),
        page.total > 100 && (React.createElement("div", { className: "between" },
            React.createElement(B, { disabled: !page.offset, onClick: () => run(() => load(page.offset - 100)) }, "\u4E0A\u4E00\u9875"),
            React.createElement("small", null,
                page.offset + 1,
                " \u2013 ",
                page.offset + page.items.length,
                " / ",
                page.total),
            React.createElement(B, { disabled: page.offset + 100 >= page.total, onClick: () => run(() => load(page.offset + 100)) }, "\u4E0B\u4E00\u9875")))));
}
function ReconstructionScope({ request }) {
    const { s, open } = ui();
    const { keep, older, count, bytes, model, dataset, split } = request.details;
    const live = named(s.reconstruction, keep.id);
    return (React.createElement("div", { className: "source" },
        React.createElement("h3", null,
            model,
            " \u00B7 ",
            dataset,
            " \u00B7 ",
            split),
        React.createElement(Pair, { k: "\u4FDD\u7559\u65B0\u7248", v: keep.version + ' · ' + keep.count + ' 个文件 · ' + outputSize(keep.bytes) }),
        live && React.createElement(B, { onClick: () => open(React.createElement(OutputFiles, { item: live })) }, "\u67E5\u770B\u65B0\u7248\u6587\u4EF6"),
        older.length ? (React.createElement(React.Fragment, null,
            React.createElement("h3", null,
                "\u672C\u6B21\u6E05\u7406\u8303\u56F4 \u00B7 ",
                count,
                " \u4E2A\u6587\u4EF6 \u00B7 ",
                outputSize(bytes)),
            older.map((o) => (React.createElement("div", { key: o.id, className: "between" },
                React.createElement("span", null,
                    o.version,
                    " \u00B7 ",
                    o.count,
                    " \u4E2A\u6587\u4EF6 \u00B7 ",
                    outputSize(o.bytes)),
                React.createElement(B, { onClick: () => open(React.createElement(OutputFiles, { item: named(s.reconstruction, o.id) })) }, "\u67E5\u770B\u65E7\u7248\u6E05\u5355")))),
            React.createElement(Note, { tone: "warn" }, "\u786E\u8BA4\u540E\u53EA\u6E05\u7406\u4E0A\u8FF0\u65E7\u7248\u5DF2\u767B\u8BB0\u7684\u91CD\u5EFA\u548C\u53EF\u89C6\u5316\u7ED3\u679C\uFF0C\u5220\u9664\u540E\u9700\u91CD\u65B0\u63A8\u7406\u624D\u80FD\u751F\u6210\u3002\u6A21\u578B\u6743\u91CD\u3001\u6570\u636E\u96C6\u3001\u65E5\u5FD7\u548C\u914D\u7F6E\u4FDD\u7559\u3002"))) : (React.createElement("p", null, "\u8FD9\u6B21\u6CA1\u6709\u8981\u6E05\u7406\u7684\u65E7\u7ED3\u679C\u3002"))));
}
function ReconstructionResults() {
    const { s, open, act } = ui();
    const groups = s.reconstruction.filter((v) => v.id === v.series).reverse();
    const states = {
        waiting: '等待模型写入',
        ready: '已核验',
        current: '已确认可用',
        failed: '未通过核验',
        cleaning: '正在复核清单',
        blocked: '清理已停止',
        cleaned: '旧结果已清理',
        preserved: '保留，不清理',
    };
    return (React.createElement("div", { className: "columns" },
        React.createElement("div", { className: "stack" },
            !groups.length && (React.createElement(Panel, null,
                React.createElement(Empty, { icon: "layers", title: "\u8FD8\u6CA1\u6709\u91CD\u5EFA\u7ED3\u679C", sub: "\u4E3A\u540C\u4E00\u6A21\u578B\u548C\u8BC4\u4EF7\u6570\u636E\u521B\u5EFA\u4E00\u7EC4\uFF0C\u6BCF\u4E2A\u7248\u672C\u90FD\u4F1A\u5206\u5230\u72EC\u7ACB\u7684\u7A7A\u76EE\u5F55\u3002" }))),
            groups.map((g) => {
                const versions = s.reconstruction.filter((v) => v.series === g.id).reverse();
                return (React.createElement(Panel, { key: g.id, title: g.model, sub: lookup(s.idea, g.idea) + ' · ' + g.dataset + ' / ' + g.split, action: g.task ? (React.createElement(Tag, null, "\u9694\u79BB CPU \u5B9E\u9A8C")) : (React.createElement(B, { icon: "plus", onClick: () => open(React.createElement(NewReconstruction, { group: g })) }, "\u5206\u914D\u4E0B\u4E00\u7248")) }, versions.map((v) => {
                    const d = s.decision
                        .filter((x) => x.type === 'reconstruction' && x.subject === v.id)
                        .at(-1);
                    const review = d && pending(d) && d.expires > s.now;
                    const outdated = versions.some((x) => x.number > v.number && x.approval);
                    return (React.createElement("div", { className: "padded detailStack yxOutput", key: v.id },
                        React.createElement("div", { className: "between" },
                            React.createElement("div", { className: "row" },
                                React.createElement("b", null, v.version),
                                React.createElement(Tag, { tone: review
                                        ? 'amber'
                                        : v.status === 'current'
                                            ? 'green'
                                            : v.status === 'failed'
                                                ? 'red'
                                                : 'slate' }, review ? '待本人确认' : states[v.status])),
                            React.createElement("small", null, date(v.created))),
                        v.count > 0 && (React.createElement("p", null,
                            "\u767B\u8BB0 ",
                            v.count,
                            " \u4E2A\u6587\u4EF6 \u00B7 ",
                            outputSize(v.bytes),
                            v.removed > 0 && '　已清理旧版 ' + outputSize(v.removed),
                            v.replaced_by && '　由 ' + named(versions, v.replaced_by)?.version + ' 替换')),
                        v.task && (React.createElement("p", null,
                            "\u4EFB\u52A1 ",
                            short(v.task),
                            " \u00B7 \u4EE3\u7801 ",
                            short(v.commit),
                            " \u00B7 \u53C2\u6570",
                            ' ',
                            JSON.stringify(named(s.task, v.task)?.config))),
                        v.reason && React.createElement(Note, { tone: "warn" }, v.reason),
                        review && d.details.count > 0 && (React.createElement("p", null,
                            "\u91C7\u7528\u540E\u6E05\u7406 ",
                            d.details.older.map((o) => o.version).join('、'),
                            " \u7684",
                            ' ',
                            d.details.count,
                            " \u4E2A\u6587\u4EF6\uFF0C\u5171 ",
                            outputSize(d.details.bytes),
                            "\u3002")),
                        d?.status === 'rejected' && v.status === 'ready' && React.createElement("p", null, "\u6682\u4E0D\u91C7\u7528\uFF0C\u5DF2\u4FDD\u7559\u7ED3\u679C\u3002"),
                        React.createElement("div", { className: "actions" },
                            v.status !== 'cleaned' && (React.createElement(B, { icon: "folder", onClick: () => open(React.createElement(OutputLocation, { item: v })) }, v.status === 'waiting' && !v.task ? '目录与命令' : '输出目录')),
                            v.count > 0 && (React.createElement(B, { onClick: () => open(React.createElement(OutputFiles, { item: v })) }, v.status === 'cleaned' ? '历史清单' : '查看文件')),
                            review && (React.createElement(B, { tone: "primary", onClick: () => open(React.createElement(Decide, { d: d })) }, "\u6838\u5BF9\u9A8C\u6536\u8303\u56F4")),
                            !review &&
                                !outdated &&
                                !v.protected &&
                                ['ready', 'blocked'].includes(v.status) && (React.createElement(Submit, { tone: "soft", onClick: () => act('reconstruction.review', { id: v.id, revision: v.revision, request_cleanup: true }, '已重新提交到 T3') }, s.autonomous ? '单独申请清理旧版' : '重新提交验收')))));
                })));
            })),
        React.createElement(Panel, { title: "\u4F55\u65F6\u6E05\u7406\u65E7\u7ED3\u679C" },
            React.createElement("div", { className: "padded detailStack" },
                React.createElement("p", null, "1. \u5206\u914D\u76EE\u5F55\uFF0C\u5728\u539F\u6A21\u578B\u73AF\u5883\u4E2D\u6309\u793A\u4F8B\u8FD0\u884C\u91CD\u5EFA\u3002\u53D7\u7BA1 CPU \u5B9E\u9A8C\u53EF\u5728\u63D0\u6848\u4E2D\u6307\u5B9A\u7ED3\u679C\u6587\u4EF6\u3002"),
                React.createElement("p", null, "2. \u8FD0\u884C\u6210\u529F\u540E\u67E5\u770B\u65B0\u7248\u6587\u4EF6\uFF0C\u6838\u5BF9\u6548\u679C\u548C\u65E7\u7248\u6E05\u5355\u3002"),
                React.createElement("p", null, "3. \u81EA\u4E3B\u9A8C\u8BC1\u4EA4\u4ED8\u4E0D\u5220\u9664\u5386\u53F2\u6210\u679C\u3002\u53EA\u6709\u53E6\u884C\u53D1\u8D77\u6E05\u7406\u5E76\u5728 T3 \u786E\u8BA4\u5220\u9664\u8303\u56F4\u540E\uFF0C\u624D\u4F1A\u6E05\u7406\u65E7\u6587\u4EF6\u3002"),
                React.createElement(Note, null, "\u5931\u8D25\u3001\u6682\u4E0D\u91C7\u7528\u6216\u672A\u786E\u8BA4\u65F6\u4FDD\u7559\u65E7\u7ED3\u679C\u3002\u6A21\u578B\u6743\u91CD\u3001\u914D\u7F6E\u3001\u65E5\u5FD7\u3001\u6307\u6807\u3001\u6570\u636E\u96C6\u548C\u5DF2\u6709\u76EE\u5F55\u4E0D\u53C2\u4E0E\u6E05\u7406\u3002"),
                React.createElement(Pair, { k: "\u7D2F\u8BA1\u6E05\u7406\u6587\u4EF6\u5927\u5C0F", v: outputSize(s.reconstruction.reduce((n, v) => n + (v.removed || 0), 0)) })))));
}
function RoundForm({ v, retry = null, prior = null, evaluationFiles = [] }) {
    const { p, s, act, go } = ui(), demo = p.fixture;
    const [f, set, b] = useForm({
        name: v.name + ' · 对照实验',
        device: 'cpu',
        purpose: prior?.purpose || 'validation',
        split_role: prior?.split_role || 'validation',
        stage: prior?.stage || '方法验证',
        method: demo ? '固定样例上比较处理强度' : '',
        protocol: demo ? 'z_mae 与 rgb_mae，均越低越好' : '',
        split: demo ? '固定 15 点，全量评价，无训练集' : '',
        dataset: demo ? 'sample.json' : '',
        weights: 'none',
        environment: 'Python 3.12 · 标准库',
        command: '["main.py"]',
        seed: 42,
        seed_flag: demo ? '--seed' : '',
        space: demo ? '{"strength":[1,0.6]}' : '{}',
        max_count: demo ? 2 : 1,
        retries: 0,
        timeout: demo ? 5 : s.autonomous ? 7200 : 30,
        seconds_budget: demo ? 10 : s.autonomous ? 7200 : 30,
        stop_rule: '完成候选、命中阈值或预算用完即停',
        metric: '',
        op: '<=',
        value: 0,
        repair_files: '',
        evaluation_files: (prior?.evaluation_files || evaluationFiles).join('\n'),
        output_files: (prior?.output_files || []).join('\n'),
        assets: [],
        gpu: s.validation_policy?.gpu_name || '',
        checkpoint_mib: 128,
        memory_mib: prior?.memory_mib || 4096,
        hours: null,
        gpu_budget: null,
        basis: '',
        paper_metrics: '{}',
        comparable: false,
        protocol_gap: '',
        ...(retry
            ? {
                name: (prior.name + ' · 修复重跑').slice(0, 120),
                device: prior.device,
                dataset: prior.dataset,
                method: prior.method,
                protocol: prior.protocol,
                split: prior.split,
                weights: prior.weights,
                environment: prior.environment,
                command: JSON.stringify(prior.command),
                seed: prior.seed,
                seed_flag: prior.seed_flag,
                space: JSON.stringify(Object.fromEntries(Object.entries(retry.config).map(([k, x]) => [k, [x]]))),
                max_count: 1,
                timeout: prior.timeout,
                seconds_budget: prior.timeout,
                stop_rule: prior.stop_rule,
                assets: prior.assets.map((x) => x.id),
                parent_round: prior.id,
                retry_of: retry.id,
            }
            : {}),
    });
    const save = async () => {
        const a = {
            ...f,
            command: JSON.parse(f.command),
            space: JSON.parse(f.space),
            paper_metrics: JSON.parse(f.paper_metrics),
            target: f.metric ? { metric: f.metric, op: f.op, value: f.value } : null,
            output_files: f.device === 'cpu'
                ? f.output_files
                    .split('\n')
                    .map((x) => x.trim())
                    .filter(Boolean)
                : [],
            evaluation_files: f.device === 'cpu'
                ? f.evaluation_files
                    .split('\n')
                    .map((x) => x.trim())
                    .filter(Boolean)
                : [],
            repair_files: f.repair_files
                .split('\n')
                .map((x) => x.trim())
                .filter(Boolean),
        };
        await act('round.propose', { ...a, variant: v.id, revision: v.revision, commit: v.commit }, s.autonomous ? '已核对方案，请查看任务状态' : '已提交，请核对授权边界', () => go(s.autonomous ? 'run' : 'inbox'));
    };
    return (React.createElement(Dialog, { title: retry ? '重新评估并重跑' : '提出实验轮次', wide: true, sub: v.name + ' · ' + short(v.commit) + (s.autonomous ? ' · 方向内自主验证' : ' · 提交后需要单独批准'), actions: React.createElement(Submit, { disabled: !f.name || !f.method || !f.protocol || !f.split || !f.dataset, onClick: save }, s.autonomous ? f.device === "gpu" && !s.validation_policy?.gpu_live ? "核对设备与预算" : "提交并排队" : "提交审批") },
        React.createElement("div", { className: "form2" },
            s.autonomous && React.createElement(React.Fragment, null,
                React.createElement(FieldInput, { title: "\u9A8C\u8BC1\u9636\u6BB5", ...b('stage') }),
                React.createElement(Select, { title: "\u7528\u9014", ...b('purpose'), options: [["validation", "验证"], ["check", "环境核验"], ["baseline", "固定对照"], ["optimization", "调参"], ["training", "训练"], ["finetune", "微调"], ["inference", "推理"], ["evaluation", "评估"]] }),
                React.createElement(Select, { title: "\u5212\u5206\u89D2\u8272", ...b('split_role'), options: [["validation", "验证"], ["training", "训练"], ["test", "正式测试"]] })),
            React.createElement(FieldInput, { title: "\u8F6E\u6B21\u540D", ...b('name') }),
            React.createElement(Select, { title: "\u7533\u8BF7\u8BBE\u5907", ...b('device'), options: [
                    ['cpu', 'CPU · 本机隔离'],
                    ['gpu', s.validation_policy?.gpu_live ? 'GPU · 自动训练与推理' : s.autonomous ? 'GPU · 仅评估与外机准备' : 'GPU · 仅提交待审草案'],
                ] })),
        React.createElement(FieldInput, { title: "\u65B9\u6CD5\u8FB9\u754C", ...b('method') }),
        v.reproduction && (React.createElement("div", { className: "source" },
            React.createElement("h3", null, "\u539F\u7248\u590D\u73B0\u5BF9\u7167"),
            React.createElement(FieldInput, { title: "\u8BBA\u6587\u62A5\u544A\u503C\uFF08JSON\uFF0C\u53EF\u7559\u7A7A\u5BF9\u8C61\uFF09", ...b('paper_metrics') }),
            React.createElement(FieldInput, { title: "\u8BC4\u4EF7\u53E3\u5F84\u3001\u5DEE\u5F02\u4E0E\u4E0D\u53EF\u6BD4\u9879", ...b('protocol_gap'), area: 2 }),
            React.createElement(Check, { ...b('comparable') }, "\u5DF2\u6838\u5BF9\u6570\u636E\u8303\u56F4\u3001\u8BC4\u4EF7\u534F\u8BAE\u4E0E\u5355\u4F4D\uFF0C\u4EC5\u6BD4\u8F83\u540C\u540D\u6307\u6807"))),
        React.createElement("div", { className: "form2" },
            React.createElement(FieldInput, { title: "\u8BC4\u4EF7\u534F\u8BAE", ...b('protocol') }),
            React.createElement(FieldInput, { title: "\u6570\u636E\u4E0E\u5212\u5206", ...b('split') }),
            ['dataset', 'weights'].map((kind) => {
                const choices = (s.local_references || []).filter((x) => x.idea === v.idea && x.mode === kind);
                const data = kind === 'dataset';
                const selected = f[kind].startsWith('ref:');
                return (React.createElement("div", { key: kind },
                    !!choices.length && (React.createElement(Select, { title: data ? '数据集来源' : '权重来源', value: selected ? f[kind] : '', set: (value) => set(kind, value || (data ? '' : 'none')), options: [
                            ['', data ? '代码版本中的文件' : '无权重或代码版本中的文件'],
                            ...choices.map((x) => [
                                'ref:' + x.id,
                                '只读 · ' + x.label + ' · ' + x.version.slice(0, 8),
                            ]),
                        ] })),
                    (!selected || !choices.length) && (React.createElement(FieldInput, { title: data ? '冻结的数据文件' : '权重文件，无权重填 none', ...b(kind), placeholder: data ? '如 data/sample.json' : 'none' })),
                    selected && React.createElement("small", null,
                        "\u811A\u672C\u8BFB\u53D6 ",
                        data ? 'YANXU_DATASET' : 'YANXU_WEIGHTS',
                        " \u73AF\u5883\u53D8\u91CF")));
            })),
        React.createElement(FieldInput, { title: "\u73AF\u5883\u4E0E\u4F9D\u8D56", ...b('environment'), hint: s.autonomous ? (s.platform === 'windows' ? 'Windows 原生科研环境 · 输入只读，每次实验独立运行。' : 'CPU 使用 Ubuntu 科研环境，保留原件只读、文件和 GPU 隔离。') : "仅挂载本轮指定的只读文件。" }),
        React.createElement(FieldInput, { title: "\u5165\u53E3\u4E0E\u56FA\u5B9A\u53C2\u6570 \u00B7 JSON \u6570\u7EC4", ...b('command'), hint: "\u9996\u9879\u4E3A\u63D0\u4EA4\u5185\u7684 Python \u811A\u672C\uFF1B\u811A\u672C\u5411\u6807\u51C6\u8F93\u51FA\u5199\u5165\u5305\u542B metrics \u7684 JSON \u5BF9\u8C61\u3002" }),
        f.device === 'cpu' && !f.evaluation_files && (React.createElement(FieldInput, { title: "\u72EC\u7ACB\u5B9E\u9A8C\u8F93\u51FA\uFF08\u53EF\u9009\uFF0C\u6BCF\u884C\u4E00\u4E2A\u6587\u4EF6\u540D\uFF09", ...b('output_files'), area: 2, placeholder: "metrics.csv", hint: "\u5199\u5165 YANXU_OUTPUT_DIR \u4E2D\u5217\u51FA\u7684\u6587\u4EF6\uFF0C\u6BCF\u6B21\u8FD0\u884C\u72EC\u7ACB\u4FDD\u5B58\u3002\u81EA\u4E3B CPU \u5355\u6587\u4EF6\u6700\u9AD8 10 GiB\uFF0C\u53D7\u5269\u4F59\u78C1\u76D8\u7A7A\u95F4\u9650\u5236\u3002\u4E0E\u91CD\u5EFA\u8BC4\u4EF7\u6587\u4EF6\u4E8C\u9009\u4E00\u3002" })),
        f.device === 'cpu' && s.reconstruction && !f.output_files && (React.createElement(FieldInput, { title: "\u91CD\u5EFA\u8BC4\u4EF7\u6587\u4EF6\uFF08\u53EF\u9009\uFF0C\u6BCF\u884C\u4E00\u4E2A\u6587\u4EF6\u540D\uFF09", ...b('evaluation_files'), area: 2, placeholder: 'scene.ply\ndepth.png', hint: "\u53EA\u586B\u5199\u672C\u8F6E\u751F\u6210\u7684\u70B9\u4E91\u3001\u7F51\u683C\u6216\u56FE\u7247\u3002\u5165\u53E3\u5199\u5165 YANXU_OUTPUT_DIR \u4E0B\u5217\u51FA\u7684\u6587\u4EF6\u3002\u81EA\u4E3B CPU \u5355\u6587\u4EF6\u6700\u9AD8 10 GiB\u3002" })),
        React.createElement(FieldInput, { title: "\u5141\u8BB8\u7684\u53C2\u6570\u96C6\u5408 \u00B7 JSON \u5BF9\u8C61", ...b('space'), area: 2, hint: "\u53C2\u6570\u81EA\u52A8\u8FFD\u52A0\u4E3A --\u540D\u79F0 \u548C\u503C\u3002\u6CA1\u6709\u53EF\u53D8\u53C2\u6570\u65F6\u586B\u5199\u7A7A\u5BF9\u8C61\u3002" }),
        React.createElement("div", { className: "form3" },
            React.createElement(Num, { title: "\u7EC4\u5408\u4E0A\u9650", ...b('max_count'), min: 1, max: 100 }),
            React.createElement(Note, null, s.autonomous ? '关联原失败记录，复核后自动排队。' : '修复后的重跑须重新审批。'),
            React.createElement(Num, { title: "\u968F\u673A\u79CD\u5B50", ...b('seed'), max: 4294967295 }),
            React.createElement(Num, { title: "\u5355\u6B21\u79D2\u6570", ...b('timeout'), min: 1, max: f.device === 'gpu' ? 604800 : s.autonomous ? 7200 : 1800 }),
            React.createElement(Num, { title: "\u7D2F\u8BA1\u79D2\u6570", ...b('seconds_budget'), min: 1, max: f.device === 'gpu' ? 2592000 : 86400 }),
            React.createElement(FieldInput, { title: "\u79CD\u5B50\u53C2\u6570\uFF08\u53EF\u9009\uFF09", ...b('seed_flag'), placeholder: "--seed" })),
        f.retries > 0 && React.createElement(FieldInput, { title: "\u5141\u8BB8\u4FEE\u590D\u7684\u6587\u4EF6\uFF0C\u6BCF\u884C\u4E00\u4E2A", area: 2, ...b('repair_files') }),
        React.createElement(FieldInput, { title: "\u505C\u6B62\u89C4\u5219", ...b('stop_rule') }),
        React.createElement("div", { className: "form3" },
            React.createElement(FieldInput, { title: "\u8FBE\u6807\u6307\u6807\uFF08\u53EF\u9009\uFF09", ...b('metric'), placeholder: "\u4F8B\u5982 z_mae" }),
            React.createElement(Select, { title: "\u6BD4\u8F83", ...b('op'), options: ['<=', '>='] }),
            React.createElement(Num, { title: "\u505C\u6B62\u9608\u503C", ...b('value'), min: -1e8, max: 1e8, step: "any" })),
        f.device === 'gpu' && (React.createElement(React.Fragment, null,
            s.validation_policy?.gpu_live ? React.createElement(Note, null, "\u5355\u5361\u53D7\u7BA1 GPU\u3002\u63D0\u4EA4\u540E\u81EA\u52A8\u6392\u961F\uFF0C\u811A\u672C\u987B\u4F7F\u7528 CUDA\u3002\u68C0\u67E5\u70B9\u8BF7\u4E3B\u52A8\u4FDD\u5B58\u5230 YANXU_CHECKPOINT\u3002") : React.createElement(Note, { tone: "warn" }, "\u672A\u6838\u5B9E\u8BBE\u5907\u548C\u8FD0\u884C\u73AF\u5883\uFF0C\u4EC5\u751F\u6210\u9884\u7B97\u8BB0\u5F55\u3002"),
            s.validation_policy?.gpu_sharing && React.createElement(Note, null, ['inference', 'evaluation'].includes(f.purpose) && f.memory_mib > 0 && f.memory_mib <= s.validation_policy.gpu_sharing.max_mib
                ? '可共享显卡，最多 ' + s.validation_policy.gpu_sharing.max_jobs + ' 项并发。显存不足或独占任务在前时排队。'
                : '此任务独占显卡。只有申报显存不超过 ' + s.validation_policy.gpu_sharing.max_mib + ' MiB 的推理或评估可共享。'),
            React.createElement("div", { className: "form2" },
                React.createElement(Pair, { k: "\u6307\u5B9A\u8BBE\u5907", v: s.validation_policy?.gpu_name || "未准入" }),
                React.createElement(Num, { title: "\u68C0\u67E5\u70B9\u4E0A\u9650 MiB", ...b("checkpoint_mib"), min: 1, max: 4096 }),
                React.createElement(Num, { title: "\u663E\u5B58\u9700\u6C42 MiB", ...b('memory_mib') }),
                React.createElement(Num, { title: "\u9884\u8BA1\u5355\u9879\u7528\u91CF\uFF08GPU \u5C0F\u65F6\uFF09", ...b('hours'), step: "any" }),
                React.createElement(Num, { title: "\u603B\u9884\u7B97\uFF08GPU \u5C0F\u65F6\uFF09", ...b('gpu_budget'), step: "any" })),
            React.createElement(FieldInput, { title: "\u4F30\u7B97\u4F9D\u636E", ...b('basis') }))),
        s.asset.length > 0 && (React.createElement(React.Fragment, null,
            React.createElement("h3", null, "\u5F15\u7528\u672C\u9879\u76EE\u8D44\u4EA7"),
            React.createElement(Groups, { items: s.asset.map((x) => [x.id, x.name + ' v' + x.version]), values: f.assets, set: (v) => set('assets', v) })))));
}
function PickVariant({ next }) {
    const { s, open } = ui();
    return (React.createElement(Dialog, { title: "\u9009\u62E9\u6765\u6E90\u65B9\u6848" },
        React.createElement("div", { className: "list" }, s.variant.map((v) => (React.createElement("button", { key: v.id, onClick: () => open(next(v)) },
            React.createElement(Icon, { name: "layers" }),
            React.createElement("div", { className: "grow" },
                React.createElement("b", null, v.name),
                React.createElement("p", null, lookup(s.idea, v.idea))),
            React.createElement(Stamp, { commit: v.commit }))))),
        !s.variant.length && React.createElement(Empty, { title: "\u8BF7\u5148\u5728\u6F14\u5316\u56FE\u4E2D\u521B\u5EFA\u65B9\u6848" })));
}
function Runs() {
    const { s, open, p, act, go, confirm } = ui(), [tab, set] = state('round');
    const occupied = s.task.filter(active).length;
    const header = (React.createElement(React.Fragment, null,
        React.createElement(Head, { title: "\u4EFB\u52A1\u4E0E\u5B9E\u9A8C", sub: tab === 'outputs'
                ? '查看每次重建的输出，确认新版可用后再清理旧结果。'
                : occupied +
                    ' 个执行或待核实 · ' +
                    s.task.filter((t) => t.status === 'queued').length +
                    ' 个排队 · ' +
                    s.run.length +
                    ' 条 Agent 记录' }, tab !== 'outputs' && React.createElement(Control, null)),
        React.createElement("div", { className: "between" },
            React.createElement(Switch, { value: tab, set: set, items: [
                    ['round', '实验轮次'],
                    ...(s.reconstruction ? [['outputs', '重建结果']] : []),
                    ['compare', '指标对比'],
                    ['jobs', '全部尝试 ' + s.task.length],
                    ['agents', 'Agent 树'],
                ] }),
            tab === 'outputs' ? (React.createElement(B, { icon: "plus", tone: "primary", onClick: () => open(React.createElement(NewReconstruction, null)) }, "\u65B0\u5EFA\u91CD\u5EFA\u7EC4")) : (React.createElement(B, { icon: "plus", tone: "primary", onClick: () => open(React.createElement(PickVariant, { next: (v) => React.createElement(RoundForm, { v: v }) })) }, "\u65B0\u5EFA\u8F6E\u6B21")))));
    if (tab === 'outputs')
        return (React.createElement(React.Fragment, null,
            header,
            React.createElement(ReconstructionResults, null)));
    return (React.createElement(React.Fragment, null,
        header,
        !s.autonomous && !s.batch.some((b) => b.status === 'active') && s.control_until <= s.now && (React.createElement(Note, null, "\u4EA4\u4E92\u6388\u6743\u672A\u5F00\u542F\u3002\u5019\u9009\u53EF\u4EE5\u767B\u8BB0\uFF0C\u6267\u884C\u5668\u4F1A\u7B49\u5F85\u4F60\u5F00\u542F\u4EA4\u4E92\u6216\u660E\u786E\u6279\u51C6\u5408\u6210\u6837\u4F8B\u6279\u6B21\u3002")),
        React.createElement("div", { className: "columns" },
            React.createElement("div", { className: "stack" },
                tab === 'compare' && React.createElement(Comparison, null),
                tab === 'round' &&
                    s.round
                        .slice()
                        .reverse()
                        .map((r) => {
                        const jobs = s.task.filter((j) => j.round === r.id), used = jobs.filter((t) => !t.previous).length, seconds = jobs.reduce((n, t) => n + (t.seconds || 0), 0);
                        const d = s.decision.find((x) => x.subject === r.id);
                        return (React.createElement(Panel, { key: r.id, title: React.createElement("span", { className: "row" },
                                r.name,
                                React.createElement(Tag, { s: r.status })), sub: lookup(s.idea, r.idea) + ' / ' + lookup(s.variant, r.variant), action: React.createElement(Stamp, { commit: r.commit }) },
                            React.createElement("div", { className: "padded detailStack" },
                                React.createElement("div", { className: "summaryStrip" },
                                    React.createElement("div", null,
                                        React.createElement("small", null, "\u8BBE\u5907"),
                                        React.createElement("b", null, r.device.toUpperCase())),
                                    React.createElement("div", null,
                                        React.createElement("small", null, "\u7EC4\u5408"),
                                        React.createElement("b", null,
                                            used,
                                            " / ",
                                            r.selected?.length || r.max_count)),
                                    React.createElement("div", null,
                                        React.createElement("small", null, r.autonomous ? '计划候选' : '已批准'),
                                        React.createElement("b", null,
                                            r.selected?.length || 0,
                                            " / ",
                                            r.candidates?.length || r.max_count)),
                                    React.createElement("div", null,
                                        React.createElement("small", null, "\u5269\u4F59\u65F6\u957F"),
                                        React.createElement("b", null,
                                            Math.max(0, r.seconds_budget - seconds).toFixed(1),
                                            " s"))),
                                React.createElement("p", null,
                                    r.protocol,
                                    " \u00B7 ",
                                    r.split),
                                React.createElement(Data, { title: "\u67E5\u770B\u641C\u7D22\u7A7A\u95F4\u548C\u505C\u6B62\u6761\u4EF6", data: {
                                        space: r.space,
                                        target: r.target,
                                        stop: r.stop_rule,
                                        command: r.command,
                                        environment: r.environment,
                                        assets: r.assets,
                                        input_refs: r.input_refs,
                                        output_files: r.output_files,
                                        evaluation_files: r.evaluation_files,
                                    } }),
                                r.device === 'gpu' && !s.validation_policy?.gpu_live && (React.createElement(Note, { tone: "warn" },
                                    "GPU \u4EFB\u52A1\u53D7\u963B\uFF0C\u5C1A\u672A\u9A8C\u8BC1\u8BBE\u5907\u51C6\u5165\u3002",
                                    !r.hours || !r.memory_mib ? '成本信息尚不齐全。' : '')),
                                r.reason && React.createElement(Note, null, r.reason),
                                jobs.length > 0 && React.createElement(Tasks, { rows: jobs }),
                                React.createElement("div", { className: "actions" },
                                    r.status === 'pending' && d && (React.createElement(B, { onClick: () => open(React.createElement(Decide, { d: d })) }, "\u67E5\u770B\u5F85\u5BA1\u8FB9\u754C")),
                                    r.status === 'approved' && (React.createElement(React.Fragment, null,
                                        React.createElement(B, { tone: "primary", icon: "plus", disabled: !r.selected?.length ||
                                                used >= r.selected.length ||
                                                jobs.some((t) => t.goal_hit), onClick: () => confirm('登记剩余候选', React.createElement(React.Fragment, null,
                                                React.createElement("p", null, "\u4EC5\u5C06\u7814\u7A76\u8005\u9010\u9879\u6279\u51C6\u7684\u914D\u7F6E\u52A0\u5165\u961F\u5217\u3002\u5728\u4EA4\u4E92\u6388\u6743\u5185\u4F1A\u7ACB\u5373\u5C1D\u8BD5\u6267\u884C\u3002"),
                                                React.createElement(Code, { data: r.space })), () => act('experiment.enqueue', { round: r.id, revision: r.revision, all: true }, '已登记候选，启动前会再次核验'), '加入队列') }, "\u52A0\u5165\u961F\u5217"),
                                        React.createElement(B, { tone: "dangerSoft", onClick: () => confirm('撤销实验轮次', '已排队和运行中的尝试将停止，保留诊断。', () => act('round.revoke', { id: r.id, revision: r.revision }, '已撤销轮次'), '撤销', true) }, "\u64A4\u9500"))),
                                    React.createElement(B, { onClick: () => open(React.createElement(RoundForm, { v: named(s.variant, r.variant), evaluationFiles: r.evaluation_files })) }, "\u63D0\u51FA\u4E0B\u4E00\u8F6E")))));
                    }),
                tab === 'round' && !s.round.length && (React.createElement(Panel, null,
                    React.createElement(Empty, { title: "\u8FD8\u6CA1\u6709\u5B9E\u9A8C\u8F6E\u6B21", icon: "run", sub: "\u5148\u9009\u5B9A\u65B9\u6848\uFF0C\u518D\u767B\u8BB0\u65B9\u6CD5\u3001\u8F93\u5165\u3001\u9884\u7B97\u548C\u5141\u8BB8\u7684\u53D8\u5316\u9879\u3002" }))),
                tab === 'jobs' && (React.createElement(Panel, { title: "\u5C1D\u8BD5\u8BB0\u5F55" },
                    React.createElement(Tasks, { rows: s.task.slice().reverse() }),
                    !s.task.length && React.createElement(Empty, { title: "\u5C1A\u65E0\u5C1D\u8BD5" }))),
                tab === 'agents' && (React.createElement(Panel, { title: "Agent \u4E0E\u6267\u884C\u8EAB\u4EFD" },
                    React.createElement("div", { className: "padded detailStack" },
                        React.createElement(Note, null, "\u684C\u9762\u81EA\u52A8\u6D3E\u53D1\u672A\u9A8C\u8BC1\u3002\u903B\u8F91\u4E3B\u8EAB\u4EFD\u548C\u6267\u884C\u4E2D\u7684 Agent \u5206\u522B\u8BA1\u6570\u3002"),
                        s.idea.map((i) => (React.createElement("div", { className: "source", key: i.id },
                            React.createElement("div", { className: "between" },
                                React.createElement("b", null,
                                    "I",
                                    i.number,
                                    " \u00B7 ",
                                    i.name),
                                React.createElement(Tag, null, s.binding.some((b) => b.active && b.idea === i.id) ? '已关联' : '待关联')),
                            s.variant
                                .filter((v) => v.idea === i.id)
                                .map((v) => (React.createElement(Pair, { key: v.id, k: v.name, v: React.createElement("code", null, v.path) }))),
                            s.run
                                .filter((r) => r.idea === i.id)
                                .map((r) => (React.createElement("div", { key: r.id, style: { paddingLeft: r.depth * 24 } },
                                label(r.role),
                                " \u00B7 ",
                                r.model,
                                " \u00B7 ",
                                r.effort,
                                React.createElement(Tag, { s: r.status })))),
                            React.createElement(B, { onClick: () => go('graph', i.id) }, "\u7BA1\u7406\u65B9\u6848")))))))),
            React.createElement("div", { className: "stack" },
                React.createElement(InfoGPU, null),
                React.createElement(Panel, { title: "\u6388\u6743\u72B6\u6001" },
                    React.createElement("div", { className: "padded detailStack" },
                        s.autonomous ? React.createElement(Pair, { k: "\u6267\u884C\u6A21\u5F0F", v: "\u65B9\u5411\u5185\u81EA\u4E3B\u8C03\u5EA6" }) : React.createElement(Pair, { k: "\u4EA4\u4E92\u5BBD\u9650", v: s.policy.effective.grace + ' 秒' }),
                        React.createElement(Pair, { k: "CPU \u5E76\u884C", v: s.autonomous ? "不设任务数上限 · CPU 达到 80% 排队" : s.policy.effective.cpu }),
                        React.createElement(Pair, { k: "\u6D3B\u8DC3 Agent", v: s.run.filter(active).length }),
                        React.createElement(Pair, { k: "\u53D7\u7BA1 GPU \u4F5C\u4E1A", v: s.task.filter((t) => t.device === 'gpu' && active(t)).length }),
                        React.createElement(B, { onClick: () => go('tune'), icon: "tune" }, "\u8C03\u6574\u8FD0\u884C\u53C2\u6570")))))));
}
function Tasks({ rows }) {
    const { open } = ui();
    return (React.createElement("div", { className: "list" }, rows.map((t) => (React.createElement("button", { key: t.id, onClick: () => open(React.createElement(Log, { t: t })) },
        React.createElement("div", { className: "grow" },
            React.createElement("div", { className: "row" },
                React.createElement("code", null,
                    "#",
                    t.attempt),
                React.createElement("b", null, t.name),
                React.createElement(Tag, { s: t.status })),
            React.createElement("p", null,
                t.reason,
                " \u00B7 ",
                JSON.stringify(t.config)),
            t.metrics && (React.createElement("div", { className: "tags" }, Object.entries(t.metrics).map(([k, n]) => (React.createElement("code", { key: k },
                k,
                " ",
                String(n))))))),
        React.createElement("small", null, t.seconds != null ? t.seconds + ' s' : date(t.created)),
        React.createElement(Icon, { name: "right" }))))));
}
function Log({ t }) {
    const { s, call, act, run, confirm, open } = ui(), job = named(s.task, t.id) || t, r = named(s.round, t.round), v = named(s.variant, t.variant);
    const [out, display] = state(null), [stream, channel] = state('stdout');
    const load = async (n) => display(await call('log.get', { task: t.id, stream, offset: n }));
    return (React.createElement(Dialog, { title: job.name + ' · 尝试 ' + job.attempt, sub: job.reason, wide: true, actions: React.createElement(React.Fragment, null,
            !['succeeded', 'cancelled', 'failed'].includes(job.status) && (React.createElement(B, { tone: "dangerSoft", onClick: () => confirm('取消任务树', '将停止此任务和依赖它的任务，保留已有诊断。', () => act('run.stop', { scope: 'task', id: job.id, revision: job.revision }, '已登记取消，等待进程退出'), '确定取消', true) }, "\u53D6\u6D88\u4EFB\u52A1\u6811")),
            job.status === 'failed' && r && (React.createElement(B, { tone: "primary", onClick: () => open(React.createElement(RoundForm, { v: v, prior: r, retry: job })) }, "\u91CD\u65B0\u4F30\u7B97\u5E76\u91CD\u8DD1"))) },
        React.createElement("div", { className: "form2" },
            React.createElement(Pair, { k: "\u8FD0\u884C\u72B6\u6001", v: React.createElement(Tag, { s: job.status }) }),
            React.createElement(Pair, { k: "\u63D0\u4EA4", v: React.createElement(Stamp, { commit: job.commit }) }),
            React.createElement(Pair, { k: "\u79CD\u5B50", v: job.seed }),
            React.createElement(Pair, { k: "\u5CF0\u503C\u5185\u5B58", v: job.peak_kib ? job.peak_kib + ' KiB' : '未知' })),
        React.createElement(Pair, { k: "\u547D\u4EE4", v: React.createElement("code", null, job.command.join(' ')) }),
        React.createElement(Pair, { k: "\u4EA7\u7269", v: job.path || '等待启动' }),
        job.metrics && React.createElement(Code, { data: job.metrics }),
        React.createElement(Data, { title: "\u914D\u7F6E\u3001\u8BC1\u636E\u4E0E\u9000\u51FA\u539F\u56E0", data: job }),
        React.createElement("div", { className: "row" },
            React.createElement(Select, { value: stream, set: (x) => {
                    channel(x);
                    display(null);
                }, options: [
                    ['stdout', '输出'],
                    ['stderr', '报错'],
                ] }),
            React.createElement(B, { onClick: () => run(() => load(0)) }, "\u8BFB\u53D6\u65E5\u5FD7\u7247\u6BB5"),
            out?.remaining > 0 && (React.createElement(B, { onClick: () => run(() => load(out.next)) },
                "\u4E0B\u4E00\u6BB5 \u00B7 \u4F59 ",
                out.remaining,
                " \u5B57"))),
        out && React.createElement(Code, { data: out.content || '暂无内容' })));
}
function Works() {
    const { s, p, open, act, confirm } = ui();
    return (React.createElement(React.Fragment, null,
        React.createElement(Head, { title: "\u6210\u679C\u5DE5\u7A0B", sub: "\u6309\u72EC\u7ACB\u63D0\u4EA4\u7EC4\u5408\u65B9\u6848\uFF0C\u4FDD\u7559\u6E90\u8282\u70B9\u4E0E\u5B9E\u9A8C\u5386\u53F2\u3002" },
            React.createElement(B, { tone: "primary", icon: "plus", onClick: () => open(React.createElement(Plan, null)) }, "\u65B0\u5EFA\u7EC4\u5408")),
        React.createElement("div", { className: "cards" }, s.work.map((w) => (React.createElement(Panel, { key: w.id, title: w.name, sub: w.goal, action: React.createElement(Tag, { s: w.status }) },
            React.createElement("div", { className: "padded detailStack" },
                React.createElement("div", { className: "workPath" }, w.plan.items.map((x, i) => (React.createElement("div", { key: x.name },
                    React.createElement("span", null,
                        React.createElement(Icon, { name: "layers", size: 15 })),
                    React.createElement("div", { className: "grow" },
                        React.createElement("b", null, label(x.name)),
                        React.createElement("p", null, lookup(s.idea, x.idea))),
                    React.createElement(Stamp, { commit: x.commit }))))),
                React.createElement(Pair, { k: "\u73AF\u5883", v: w.plan.dependencies }),
                React.createElement(Pair, { k: "\u6570\u636E", v: w.plan.data }),
                w.conflicts.length > 0 && React.createElement(Note, { tone: "warn" }, w.conflicts.join('；')),
                w.receipt?.status === 'runnable' && (React.createElement(React.Fragment, null,
                    React.createElement("h3", null, "\u72EC\u7ACB\u4F5C\u7528\u6838\u9A8C"),
                    React.createElement("div", { className: "effects" }, Object.entries(w.receipt.ablation_changed_rows).map(([m, n]) => (React.createElement("div", { key: m },
                        React.createElement("span", null, label(m)),
                        React.createElement("div", { className: "progress" },
                            React.createElement("i", { style: {
                                    width: Math.min(100, (100 * Number(n)) / Math.max(1, w.receipt.metrics.points || Number(n))) + '%',
                                } })),
                        React.createElement("small", null,
                            String(n),
                            " \u884C\u53D8\u5316"))))),
                    React.createElement("div", { className: "tags" }, Object.entries(w.receipt.metrics).map(([k, x]) => (React.createElement("code", { key: k },
                        k,
                        " ",
                        String(x))))))),
                w.path && React.createElement(Pair, { k: "\u4F4D\u7F6E", v: React.createElement("code", null, w.path) }),
                React.createElement(Data, { title: "\u51BB\u7ED3\u7684\u6765\u6E90\u4E0E\u9009\u62E9", data: w.plan }),
                w.receipt && React.createElement(Data, { title: "\u5B9E\u9645\u8FD0\u884C\u56DE\u6267", data: w.receipt }),
                React.createElement("div", { className: "actions" },
                    w.status === 'planned' && (React.createElement(B, { tone: "primary", icon: "play", onClick: () => confirm('集成并核验 ' + w.name, React.createElement(React.Fragment, null,
                            React.createElement("p", null, "\u5C06\u72EC\u7ACB\u68C0\u51FA\u56FA\u5B9A\u7248\u672C\uFF0C\u6309\u9009\u9879\u9002\u914D\u5165\u53E3\uFF0C\u5E76\u5728\u5E72\u51C0\u76EE\u5F55\u4F7F\u7528\u9694\u79BB CPU \u505A\u4E00\u6B21\u5C0F\u6837\u9A8C\u8BC1\u3002\u6838\u9A8C\u9650\u65F6 24 \u79D2\uFF0C\u65E0 GPU\u3001\u65E0\u5916\u90E8\u7F51\u7EDC\u3002"),
                            React.createElement(Code, { data: w.plan.order })), async () => {
                            const out = await act('work.integrate', { id: w.id, revision: w.revision, signature: w.signature, verify: true }, '集成检查已结束');
                            if (out.status !== 'runnable')
                                open(React.createElement(Detail, { title: "\u672A\u901A\u8FC7\u590D\u8DD1\u6838\u9A8C", data: out.receipt || out.conflicts }));
                        }, '批准并核验') }, "\u96C6\u6210\u5E76\u6838\u9A8C")),
                    w.status === 'runnable' && (React.createElement("a", { className: "button primary", href: exportLink(p.id, w.id) },
                        React.createElement(Icon, { name: "download" }),
                        "\u4E0B\u8F7D\u72EC\u7ACB\u5DE5\u7A0B")),
                    React.createElement(B, { icon: "copy", onClick: () => open(React.createElement(Plan, { previous: w })) }, "\u53E6\u5B58\u7EC4\u5408"))))))),
        !s.work.length && (React.createElement(Panel, null,
            React.createElement(Empty, { title: "\u8FD8\u6CA1\u6709\u6210\u679C\u5DE5\u7A0B", sub: "\u5148\u5728\u65B9\u6848\u4E2D\u4FDD\u5B58\u6539\u52A8\uFF0C\u518D\u6309\u6587\u4EF6\u9009\u62E9\u6765\u81EA\u4E0D\u540C\u60F3\u6CD5\u7684\u7248\u672C\u3002", icon: "work" },
                React.createElement(B, { onClick: () => open(React.createElement(Plan, null)) }, "\u9009\u62E9\u6765\u6E90"))))));
}
function Plan({ previous = null }) {
    const { p, s, call, run, act } = ui(), [f, set, b] = useForm({
        name: previous ? previous.name + ' · 副本' : '',
        goal: previous?.goal || '',
        custom: !p.fixture || (previous && !previous.plan.fixture),
        command: '["main.py"]',
        dependencies: 'Python 3.12，标准库',
        data: '',
        expected: '',
    });
    const [picked, choose] = state({});
    const load = async (v, commit = null, old = null) => {
        const meta = await call('variant.diff', { id: v.id, commit: commit || v.commit });
        const item = {
            idea: v.idea,
            variant: v.id,
            name: v.module || v.name,
            files: [],
            commit: meta.commit,
            note: '',
            ...old,
        };
        const contract = {
            requires: item.requires || [],
            interfaces: item.interfaces || {},
            config: item.config || {},
            weights: item.weights || {},
            environment: item.environment || {},
            unit: item.unit || ['test.py'],
            ablation: item.ablation || ['main.py', '--skip', item.name],
        };
        choose((prev) => ({ ...prev, [v.id]: { meta, item, contract: fmt(contract) } }));
    };
    effect(() => {
        if (previous)
            run(async () => {
                for (const item of previous.plan.items)
                    await load(named(s.variant, item.variant), item.commit, item);
            });
    }, []);
    const selected = Object.values(picked);
    const edit = (id, k, value) => choose((prev) => ({ ...prev, [id]: { ...prev[id], item: { ...prev[id].item, [k]: value } } }));
    const save = async () => {
        const items = selected.map((z) => f.custom
            ? {
                ...z.item,
                ...JSON.parse(z.contract),
                idea: z.item.idea,
                variant: z.item.variant,
                commit: z.item.commit,
                files: z.item.files,
                name: z.item.name,
            }
            : z.item);
        const a = { name: f.name, goal: f.goal, custom: !!f.custom, items };
        await act('work.plan', f.custom
            ? {
                ...a,
                command: JSON.parse(f.command),
                expected: JSON.parse(f.expected),
                data: f.data,
                dependencies: f.dependencies,
            }
            : a, '组合已冻结，请核对依赖与冲突');
    };
    return (React.createElement(Dialog, { title: "\u4FDD\u5B58\u72EC\u7ACB\u7EC4\u5408", wide: true, sub: "\u6BCF\u4E00\u9879\u90FD\u9009\u62E9\u5177\u4F53\u7248\u672C\u4E0E\u6587\u4EF6\uFF0C\u672A\u9009\u6539\u52A8\u4E0D\u4F1A\u81EA\u52A8\u5408\u5165\u3002", actions: React.createElement(Submit, { onClick: save, disabled: !f.name || !f.goal || !selected.length || selected.some((x) => !x.item.files.length) }, "\u51BB\u7ED3\u6E05\u5355\u5E76\u68C0\u67E5") },
        React.createElement("div", { className: "form2" },
            React.createElement(FieldInput, { title: "\u5DE5\u7A0B\u540D\u79F0", ...b('name') }),
            React.createElement(FieldInput, { title: "\u7814\u7A76\u76EE\u6807", ...b('goal') })),
        p.fixture && React.createElement(Check, { ...b('custom') }, "\u4F7F\u7528\u81EA\u5B9A\u4E49\u9A8C\u8BC1\u5951\u7EA6"),
        !f.custom && (React.createElement(Note, null, "\u6837\u4F8B\u7EC4\u5408\u6BCF\u9879\u9700\u8981\u540C\u65F6\u9009\u62E9\u5165\u53E3 main.py \u548C\u6A21\u5757\u5B9E\u73B0\u3002\u68C0\u67E5\u4F1A\u6309\u4F9D\u8D56\u987A\u5E8F\u9002\u914D\u5171\u540C\u5165\u53E3\u3002")),
        s.variant.map((v) => {
            const x = picked[v.id];
            return (React.createElement("div", { className: "source", key: v.id },
                React.createElement("div", { className: "between" },
                    React.createElement(Check, { value: !!x, set: (on) => {
                            if (on)
                                run(() => load(v));
                            else {
                                const q = { ...picked };
                                delete q[v.id];
                                choose(q);
                            }
                        } },
                        lookup(s.idea, v.idea),
                        " / ",
                        v.name),
                    React.createElement(Stamp, { commit: v.commit })),
                x && (React.createElement(React.Fragment, null,
                    React.createElement(Select, { title: "\u56FA\u5B9A\u63D0\u4EA4", options: x.meta.versions.map((z) => [z, z]), value: x.meta.commit, set: (z) => run(() => load(v, z)) }),
                    x.meta.files.length ? (React.createElement(Groups, { items: x.meta.files.map((z) => [z, z]), values: x.item.files, set: (z) => edit(v.id, 'files', z) })) : (React.createElement("p", null, "\u8BE5\u63D0\u4EA4\u76F8\u5BF9\u9879\u76EE\u8D77\u70B9\u6CA1\u6709\u6539\u52A8\u3002")),
                    f.custom && (React.createElement(React.Fragment, null,
                        React.createElement(FieldInput, { title: "\u6A21\u5757\u540D", value: x.item.name, set: (z) => edit(v.id, 'name', z) }),
                        React.createElement(FieldInput, { title: "\u4F9D\u8D56\u3001\u63A5\u53E3\u3001\u914D\u7F6E\u3001\u73AF\u5883\u3001\u6743\u91CD\u3001\u5355\u6D4B\u53CA\u6D88\u878D\u547D\u4EE4", area: 7, value: x.contract, set: (z) => choose({ ...picked, [v.id]: { ...x, contract: z } }) }))),
                    React.createElement(FieldInput, { title: "\u53D6\u820D\u8BF4\u660E", value: x.item.note, set: (z) => edit(v.id, 'note', z) })))));
        }),
        f.custom && (React.createElement(React.Fragment, null,
            React.createElement(FieldInput, { title: "\u5165\u53E3\u547D\u4EE4\u6570\u7EC4", ...b('command') }),
            React.createElement(FieldInput, { title: "\u4F9D\u8D56\u6E05\u5355", ...b('dependencies') }),
            React.createElement(FieldInput, { title: "\u6570\u636E\u6E05\u5355\u53CA\u51C6\u5907\u65B9\u6CD5", ...b('data') }),
            React.createElement(FieldInput, { title: "\u51BB\u7ED3\u7684\u5B8C\u6574\u671F\u671B JSON", area: 6, hint: "\u542B\u6570\u503C metrics\u3001\u5B9E\u9645\u8C03\u7528\u7684 modules \u5217\u8868\u548C\u53EF\u6BD4\u8F83\u7684 points \u6216 result \u6570\u7EC4\u3002\u6A21\u5757\u5355\u6D4B\u5E94\u8FD4\u56DE ok \u4E3A true \u7684 JSON\u3002", ...b('expected') })))));
}
function Assets() {
    const { p, s, open, run, call, act } = ui(), [tab, set] = state('assets');
    return (React.createElement(React.Fragment, null,
        React.createElement(Head, { title: "\u79D1\u7814\u8D44\u4EA7", sub: "\u672C\u9879\u76EE\u72EC\u7ACB\u767B\u8BB0\u3002\u5916\u90E8\u77E5\u8BC6\u4EC5\u4FDD\u5B58\u5E26\u7248\u672C\u53F7\u7684\u5F15\u7528\u3002" },
            React.createElement(B, { icon: "link", onClick: () => open(React.createElement(Knowledge, null)) }, "\u5F15\u7528\u77E5\u8BC6\u5E93"),
            React.createElement(B, { tone: "primary", icon: "plus", onClick: () => open(React.createElement(AssetForm, null)) }, "\u767B\u8BB0\u8D44\u4EA7")),
        React.createElement(Switch, { value: tab, set: set, items: [
                ['assets', '项目资产 ' + s.asset.length],
                ['refs', '知识引用 ' + s.reference.length],
            ] }),
        tab === 'assets' ? (React.createElement(Panel, { title: "\u8D44\u4EA7\u7248\u672C", sub: '只读文件目录 · projects/' + p.id + '/assets' },
            React.createElement("div", { className: "list" }, s.asset
                .slice()
                .reverse()
                .map((x) => (React.createElement("button", { key: x.id, onClick: () => run(async () => open(React.createElement(AssetInfo, { x: x, checked: await call('asset.check', { id: x.id }) }))) },
                React.createElement("span", { className: "softIcon" },
                    React.createElement(Icon, { name: "asset" })),
                React.createElement("div", { className: "grow" },
                    React.createElement("b", null,
                        x.name,
                        " \u00B7 v",
                        x.version),
                    React.createElement("p", null,
                        label(x.type),
                        " / ",
                        x.location)),
                React.createElement(Tag, { s: x.status }),
                React.createElement(Icon, { name: "right" }))))),
            !s.asset.length && (React.createElement(Empty, { title: "\u672A\u767B\u8BB0\u9879\u76EE\u8D44\u4EA7", icon: "asset", sub: "\u4ECE\u65B9\u6848\u63D0\u4EA4\u4E2D\u5B9A\u4F4D\u6E90\u7801\uFF0C\u6216\u767B\u8BB0\u672C\u9879\u76EE\u5185\u7684\u53EA\u8BFB\u6570\u636E\u548C\u6743\u91CD\u3002" })))) : (React.createElement(Panel, { title: "\u6309\u9700\u67E5\u8BE2\u5F15\u7528", sub: s.health.knowledge?.state },
            React.createElement("div", { className: "list" }, s.reference.map((r) => (React.createElement("button", { key: r.id, onClick: () => run(async () => open(React.createElement(Detail, { title: "\u5F15\u7528\u56DE\u67E5", data: await call('reference.read', { id: r.id }) }))) },
                React.createElement(Icon, { name: "report" }),
                React.createElement("div", { className: "grow" },
                    React.createElement("b", null, r.title),
                    React.createElement("p", null,
                        r.source,
                        " \u00B7 \u7B2C ",
                        r.start,
                        "\u2013",
                        r.end,
                        " \u884C \u00B7 ",
                        short(r.checksum))),
                React.createElement("small", null, date(r.checked)),
                React.createElement(Icon, { name: "right" }))))),
            !s.reference.length && (React.createElement(Empty, { icon: "link", title: "\u8FD8\u6CA1\u6709\u5F15\u7528", sub: "\u68C0\u7D22\u5171\u4EAB\u6587\u732E\u3001\u7B14\u8BB0\u6216\u6A21\u677F\u5E76\u9009\u62E9\u7247\u6BB5\u3002" }))))));
}
function AssetForm({ prior = null }) {
    const { s, act, call, run } = ui(), [files, paths] = state([]), [f, set, b] = useForm({
        type: prior?.type || 'algorithm',
        name: prior?.name || '',
        variant: '',
        location: '',
        environment: '',
        description: '',
        idea: '',
    }), v = named(s.variant, f.variant);
    const load = async (id) => {
        set('variant', id);
        set('location', '');
        if (id)
            paths((await call('variant.diff', { id })).all);
    };
    return (React.createElement(Dialog, { title: prior ? '另存资产版本' : '登记资产', actions: React.createElement(Submit, { disabled: !f.name || !f.location, onClick: () => act('asset.register', {
                ...f,
                previous: prior?.id,
                commit: v?.commit,
                idea: v?.idea || f.idea,
            }) }, "\u767B\u8BB0") },
        React.createElement(FieldInput, { title: "\u540D\u79F0", ...b('name'), disabled: !!prior }),
        React.createElement(Select, { title: "\u7C7B\u578B", ...b('type'), disabled: !!prior, options: [
                'algorithm',
                'code',
                'split',
                'weights',
                'environment',
                'parameters',
                'evaluation',
                'plot',
                'data',
                'other',
            ] }),
        React.createElement(Select, { title: "\u5F15\u7528\u6765\u6E90", options: [
                ['', '本项目 assets 目录'],
                ...s.variant.map((v) => [v.id, v.name + ' · ' + short(v.commit)]),
            ], value: f.variant, set: (id) => run(() => load(id)) }),
        v ? (React.createElement(Select, { title: "\u9009\u62E9\u6587\u4EF6", ...b('location'), options: [['', '请选择文件'], ...files] })) : (React.createElement(React.Fragment, null,
            React.createElement(FieldInput, { title: "\u76F8\u5BF9\u4F4D\u7F6E", ...b('location'), hint: "\u4EC5\u8BFB\u53D6\u548C\u6821\u9A8C\u8BE5\u6587\u4EF6\u3002\u7248\u672C\u66F4\u65B0\u8BF7\u4F7F\u7528\u65B0\u7684\u6587\u4EF6\u540D\u3002" }),
            React.createElement(Select, { title: "\u5173\u8054\u60F3\u6CD5", ...b('idea'), options: [['', '项目级'], ...s.idea.map((i) => [i.id, i.name])] }))),
        React.createElement(FieldInput, { title: "\u73AF\u5883", ...b('environment') }),
        React.createElement(FieldInput, { title: "\u7528\u9014\u4E0E\u8BF4\u660E", ...b('description'), area: 2 })));
}
function AssetInfo({ x, checked }) {
    const { act, s, open } = ui(), [status, set] = state(x.status), [evidence, choose] = state('');
    return (React.createElement(Dialog, { title: x.name + ' v' + x.version, actions: React.createElement(React.Fragment, null,
            React.createElement(B, { onClick: () => open(React.createElement(AssetForm, { prior: x })) }, "\u53E6\u5B58\u7248\u672C"),
            React.createElement(Submit, { onClick: () => act('asset.status', { id: x.id, revision: x.revision, status, evidence }) }, "\u66F4\u65B0\u72B6\u6001")) },
        React.createElement(Tag, { tone: checked.intact ? 'green' : 'red' }, checked.intact ? '完整性验证通过' : '内容变动或文件缺失'),
        React.createElement(Pair, { k: "\u6240\u5728\u4F4D\u7F6E", v: x.location }),
        React.createElement(Pair, { k: "\u7248\u672C\u6458\u8981", v: React.createElement("code", null, x.digest) }),
        React.createElement(Data, { title: '被引用 ' + checked.used_by.length + ' 次', data: checked.used_by }),
        React.createElement(Select, { title: "\u9A8C\u8BC1\u72B6\u6001", options: ['unverified', 'runnable', 'verified', 'stable', 'deprecated'], value: status, set: set }),
        React.createElement(Select, { title: "\u8FD0\u884C\u4F9D\u636E", value: evidence, set: choose, options: [
                ['', '选择对应的运行证据'],
                ...[...s.task, ...s.work]
                    .filter((y) => ['succeeded', 'runnable'].includes(y.status))
                    .map((y) => [y.id, y.name + ' · ' + short(y.id)]),
            ] })));
}
function Knowledge() {
    const { s, call, act, run } = ui(), [q, query] = state(''), [path, scope] = state('01_Global'), [hits, found] = state(null), [note, show] = state(null), [idea, pick] = state(s.idea[0]?.id || '');
    const read = async (source, line = 1) => show(await call('knowledge.read', { source, line }));
    return (React.createElement(Dialog, { title: "\u68C0\u7D22\u5171\u4EAB\u77E5\u8BC6", sub: "\u6BCF\u6B21\u8BFB\u53D6\u4F1A\u5148\u68C0\u67E5\u4E3B\u673A\u548C\u6743\u9650\u3002\u4EC5\u4FDD\u5B58\u6765\u6E90\u3001\u7248\u672C\u4E0E\u884C\u53F7\uFF0C\u4E0D\u590D\u5236\u77E5\u8BC6\u5E93\u3002", wide: true, actions: React.createElement(Submit, { disabled: !note || !idea, onClick: () => act('reference.add', { idea, source: note.file_path, line: note.start_line, checksum: note.checksum }, '已记录可回查引用') }, "\u4FDD\u5B58\u5F15\u7528") },
        React.createElement("div", { className: "row" },
            React.createElement(Select, { value: path, set: scope, options: [
                    ['01_Global', '共享知识'],
                    ['07_System/Templates', '公开模板'],
                ] }),
            React.createElement("input", { placeholder: "\u5173\u952E\u8BCD", value: q, onChange: (e) => query(e.target.value) }),
            React.createElement(Submit, { icon: "search", disabled: !q, onClick: async () => {
                    found((await call('knowledge.search', { q, path })).items);
                    show(null);
                } }, "\u68C0\u7D22")),
        hits && (React.createElement("div", { className: "list" },
            hits.map((x) => (React.createElement("button", { key: x.id, onClick: () => run(() => read(x.source)) },
                React.createElement(Icon, { name: "report" }),
                x.label,
                React.createElement(Icon, { name: "right" })))),
            !hits.length && React.createElement("p", null, "\u672A\u68C0\u7D22\u5230\u5339\u914D\u9879\u3002"))),
        note && (React.createElement(React.Fragment, null,
            React.createElement(Pair, { k: "\u6765\u6E90", v: note.file_path }),
            React.createElement("p", { className: "prose" }, note.content),
            React.createElement("div", { className: "between" },
                React.createElement("small", null,
                    "\u7B2C ",
                    note.start_line,
                    "\u2013",
                    note.end_line,
                    " \u884C \u00B7 ",
                    short(note.checksum)),
                note.has_more && (React.createElement(B, { onClick: () => run(() => read(note.file_path, note.next_start_line)) }, "\u4E0B\u4E00\u7247\u6BB5"))),
            React.createElement(Select, { title: "\u5173\u8054\u60F3\u6CD5", value: idea, set: pick, options: s.idea.map((i) => [i.id, i.name]) })))));
}
const roleKeys = ['main', 'child', 'grandchild', 'manager', 'memory', 'review'];
function Settings() {
    const { s, call, act, run, open, refresh, confirm } = ui();
    const [scope, change] = state('global'), [task, select] = state(s.task[0]?.id || ''), [curr, load] = state(null), [edit, set] = state(null), [preview, show] = state(null), [dirty, mark] = state([]), [advanced, more] = state(false);
    const get = async () => {
        const c = await call('policy.get', { scope, task: scope === 'task' ? task : null });
        load(c);
        set(structuredClone(c.effective));
        show(null);
        mark([]);
    };
    effect(() => {
        if (scope !== 'task' || task)
            run(get);
    }, [scope, task]);
    if (!curr || !edit)
        return React.createElement("p", null, "\u6B63\u5728\u56DE\u8BFB\u8FD0\u884C\u53C2\u6570\u2026");
    const patch = (k, v) => {
        set({ ...edit, [k]: v });
        mark([...dirty, k]);
        show(null);
    };
    const role = (k, part) => {
        set({ ...edit, roles: { ...edit.roles, [k]: { ...edit.roles[k], ...part } } });
        mark([...dirty, ...Object.keys(part).map((t) => 'roles.' + k + '.' + t)]);
        show(null);
    };
    const payload = (reset = false) => {
        const changes = {};
        if (!reset)
            for (const k of dirty) {
                if (k.startsWith('roles.')) {
                    let [_, r, prop] = k.split('.');
                    changes.roles = changes.roles || {};
                    changes.roles[r] = { ...changes.roles[r], [prop]: edit.roles[r][prop] };
                }
                else
                    changes[k] = edit[k];
            }
        return {
            scope,
            task: scope === 'task' ? task : null,
            revision: curr.revision,
            changes,
            replace: reset,
        };
    };
    const inspect = async (reset = false) => {
        const body = payload(reset);
        const out = await call('policy.preview', body);
        show({ body, out });
    };
    const apply = async () => {
        await act('review.request', { kind: 'policy', params: { ...preview.body, signature: preview.out.signature } }, '策略已提交至 T3，批准后生效');
        await get();
    };
    const inherited = (k, role = null) => curr.layers
        .slice()
        .reverse()
        .find((x) => (role ? Object.hasOwn(x.saved.roles || {}, role) : Object.hasOwn(x.saved, k)))
        ?.scope || '内置';
    const fresh = curr.scope === scope && (scope !== 'task' || !!task);
    return (React.createElement(React.Fragment, null,
        React.createElement(Head, { title: "\u8FD0\u884C\u53C2\u6570", sub: "\u5148\u9884\u89C8\u5F71\u54CD\uFF0C\u518D\u4FDD\u5B58\u7B56\u7565\u3002\u5DF2\u8FD0\u884C\u7684\u4EFB\u52A1\u4E0D\u4F1A\u56E0\u8C03\u4F4E\u4E0A\u9650\u800C\u5F3A\u5236\u9000\u51FA\u3002" },
            React.createElement(B, { icon: "reload", onClick: () => run(get) }, "\u91CD\u65B0\u8F7D\u5165"),
            React.createElement(Submit, { disabled: !fresh || !dirty.length, onClick: () => inspect() }, "\u9884\u89C8\u53D8\u66F4")),
        React.createElement("div", { className: "between" },
            React.createElement(Switch, { value: scope, set: (k) => {
                    if (k !== 'task' || task)
                        change(k);
                }, items: [
                    ['global', '全局'],
                    ['project', '当前项目'],
                    ...(s.task.length ? [['task', '指定任务']] : []),
                ] }),
            scope === 'task' && (React.createElement(Select, { value: task, set: select, options: s.task.map((t) => [t.id, t.name + ' #' + t.attempt]) })),
            React.createElement(Tag, null,
                "\u5DF2\u4FDD\u5B58 \u00B7 r",
                curr.revision)),
        React.createElement("div", { className: "columns" },
            React.createElement("div", { className: "stack" },
                React.createElement(Panel, { title: "\u6A21\u578B\u4E0E\u6D3E\u751F", sub: "\u6BCF\u5C42\u6307\u5B9A\u552F\u4E00\u6A21\u578B\u4E0E\u601D\u8003\u5F3A\u5EA6\u3002\u7A7A\u503C\u4EE3\u8868\u672A\u8BBE\u7F6E\u3002", action: React.createElement(B, { tone: "link", onClick: () => more(!advanced) }, advanced ? '仅看三级' : '辅助角色') },
                    React.createElement("div", { className: "padded detailStack" },
                        React.createElement(Note, { tone: "warn" },
                            curr.model_status,
                            "\u3002\u672A\u9A8C\u8BC1\u6A21\u578B\u4FDD\u6301\u505C\u7528\uFF0C\u4E0D\u4F1A\u81EA\u52A8\u6539\u7528\u5176\u4ED6\u6A21\u578B\u3002"),
                        roleKeys.slice(0, advanced ? 6 : 3).map((k, n) => {
                            const x = edit.roles[k], z = curr.effective.roles[k], offers = curr.available[x.model] || ['minimal', 'low', 'medium', 'high', 'xhigh'];
                            return (React.createElement("div", { className: "role", key: k },
                                React.createElement("div", { className: "between" },
                                    React.createElement("h3", null, label(k)),
                                    n <= 1 ? (React.createElement(Check, { value: x.spawn, set: (spawn) => role(k, { spawn }) }, "\u5141\u8BB8\u6D3E\u751F")) : (React.createElement(Tag, null, "\u4E0D\u53EF\u6D3E\u751F"))),
                                React.createElement("div", { className: "roleGrid" },
                                    React.createElement(FieldInput, { title: "\u552F\u4E00\u6A21\u578B", list: "models", placeholder: "\u672A\u914D\u7F6E", value: x.model, set: (model) => role(k, { model }) }),
                                    React.createElement(Select, { title: "\u601D\u8003\u5F3A\u5EA6", value: x.effort, set: (effort) => role(k, { effort }), options: [['', '未设置'], ...offers] }),
                                    n <= 1 ? (React.createElement(Num, { title: "\u76F4\u5C5E\u5E76\u53D1", max: 200, value: x.direct, set: (direct) => role(k, { direct }) })) : (React.createElement(Pair, { k: "\u76F4\u5C5E\u4E0A\u9650", v: 0 }))),
                                React.createElement("small", null,
                                    "\u751F\u6548\u503C\u3000",
                                    z.model || '未设置',
                                    " / ",
                                    z.effort || '未设置',
                                    " \u00B7",
                                    ' ',
                                    z.spawn ? '直属 ' + z.direct : '不可派生',
                                    " \u00B7 \u6765\u6E90 ",
                                    label(inherited('roles', k)))));
                        }),
                        React.createElement("datalist", { id: "models" }, Object.keys(curr.available).map((m) => (React.createElement("option", { key: m, value: m })))))),
                s.autonomous && React.createElement(Note, null,
                    "CPU \u4F7F\u7528",
                    s.platform === 'windows' ? ' Windows ' : ' Ubuntu ',
                    "\u5168\u90E8\u53EF\u7528\u6838\u5FC3\u3002\u6309\u4E3B\u673A\u8D1F\u8F7D\u8C03\u5EA6\uFF0C\u8FBE\u5230 80% \u540E\u65B0\u4EFB\u52A1\u6392\u961F\uFF0C\u4E0D\u8BBE\u9879\u76EE\u6216 Idea \u69FD\u4F4D\u3002"),
                React.createElement(Panel, { title: "\u8D44\u6E90\u4E0E\u6388\u6743\u8FB9\u754C", sub: "\u5B50\u5B59\u603B\u91CF\u4E0D\u542B\u4E3B Agent\u3002\u4E0B\u7EA7\u8BBE\u7F6E\u4E0D\u80FD\u653E\u5BBD\u4E0A\u4E00\u7EA7\u7684\u7EA6\u675F\u3002" },
                    React.createElement("div", { className: "padded detailStack" },
                        React.createElement("div", { className: "form3" }, [
                            ['descendants', '子孙并发总上限', 0, 200],
                            ...(!s.autonomous ? [['cpu', 'CPU 并行任务', 1, 8]] : []),
                            ['grace', '交互宽限（秒）', 10, 3600],
                        ].map(([k, title, min, max]) => (React.createElement(Num, { key: k, title: title, value: edit[k], set: (v) => patch(k, v), min: min, max: max, hint: '生效 ' + curr.effective[k] + ' · ' + label(inherited(k)) })))),
                        React.createElement("div", { className: "row wrap" },
                            React.createElement(Check, { value: edit.competitive, set: (v) => patch('competitive', v) }, "\u5141\u8BB8\u7ADE\u4E89\u63A2\u7D22"),
                            React.createElement(Check, { value: edit.backfill, set: (v) => patch('backfill', v) }, "\u8BF7\u6C42 GPU \u8865\u4F4D")),
                        React.createElement("div", { className: "form2" },
                            React.createElement(Num, { title: "\u5355\u9879\u8BAD\u7EC3\u9608\u503C\uFF08GPU \u5C0F\u65F6\uFF09", step: "any", value: edit.max_gpu_hours, set: (v) => patch('max_gpu_hours', v), hint: "\u7A7A\u503C\u6309\u6210\u672C\u672A\u77E5\u5904\u7406\u3002Idea \u6D4B\u7B97\u989D\u5EA6\u5728\u300C\u7B97\u529B\u4E0E\u8C03\u5EA6\u300D\u8C03\u6574" }),
                            React.createElement(Num, { title: "\u663E\u5B58\u9608\u503C\uFF08MiB\uFF09", value: edit.max_memory_mib, set: (v) => patch('max_memory_mib', v), hint: "\u4E0D\u66FF\u4EE3\u8F6E\u6B21\u4E0E\u8BBE\u5907\u6388\u6743" })),
                        React.createElement(Note, null, "\u5F53\u524D\u53EA\u6267\u884C\u6388\u6743\u7684 CPU \u4F5C\u4E1A\u3002GPU \u9884\u7B97\u53EF\u4EE5\u9884\u5148\u767B\u8BB0\uFF0C\u8BBE\u5907\u51C6\u5165\u4E0E\u5171\u4EAB\u989D\u5EA6\u9A8C\u8BC1\u901A\u8FC7\u524D\u4E0D\u4F1A\u5F00\u542F\u81EA\u52A8\u8BAD\u7EC3\u3002"),
                        React.createElement("div", { className: "actions" },
                            React.createElement(Submit, { disabled: !fresh || !dirty.length, onClick: () => inspect() }, "\u9884\u89C8\u53D8\u66F4"),
                            React.createElement(Submit, { tone: "", onClick: () => inspect(true) }, "\u9884\u89C8\u6062\u590D\u7EE7\u627F"))))),
            React.createElement("div", { className: "stack" },
                React.createElement(Panel, { title: "\u53D8\u66F4\u5F71\u54CD" },
                    React.createElement("div", { className: "padded detailStack" },
                        preview ? (React.createElement(React.Fragment, null,
                            React.createElement(Pair, { k: "\u5F71\u54CD\u4EFB\u52A1", v: preview.out.affected.length + ' 个' }),
                            React.createElement(Data, { title: "\u4EFB\u52A1\u5217\u8868", data: preview.out.affected }),
                            Object.keys(preview.out.after)
                                .filter((k) => fmt(preview.out.before[k]) !== fmt(preview.out.after[k]))
                                .map((k) => (React.createElement(Data, { key: k, title: k, open: true, data: { 原值: preview.out.before[k], 新值: preview.out.after[k] } }))),
                            preview.out.blocked.map((t) => (React.createElement(Note, { key: t, tone: "warn" }, t))),
                            React.createElement(Data, { title: "\u5C06\u4FDD\u5B58\u7684\u503C", data: preview.out.saved }),
                            React.createElement(Submit, { onClick: apply },
                                "\u63D0\u4EA4 T3 \u5BA1\u6279 \u00B7 r",
                                curr.revision + 1))) : (React.createElement("p", null, "\u7F16\u8F91\u540E\u70B9\u51FB\u9884\u89C8\uFF0C\u6838\u5BF9\u65E7\u503C\u3001\u65B0\u503C\u3001\u4E0A\u9650\u548C\u53D7\u5F71\u54CD\u7684\u4EFB\u52A1\u3002")),
                        React.createElement("p", null, curr.boundary))),
                React.createElement(Panel, { title: "\u670D\u52A1\u7AEF\u56DE\u8BFB" },
                    React.createElement("div", { className: "padded detailStack" },
                        React.createElement(Pair, { k: "\u914D\u7F6E\u5C42\u7EA7", v: label(curr.scope) }),
                        React.createElement(Pair, { k: "\u786C\u8BF7\u6C42\u4E0A\u9650", v: "15 \u8DEF" }),
                        React.createElement(Pair, { k: "\u5171\u4EAB\u8303\u56F4", v: "\u4EC5\u672C\u7CFB\u7EDF\u53EF\u89C2\u6D4B" }),
                        React.createElement(Data, { title: "\u5DF2\u4FDD\u5B58\u7684\u8986\u76D6\u503C", data: curr.saved }),
                        React.createElement(Data, { title: "\u5F53\u524D\u5C42\u751F\u6548\u503C", data: curr.effective }),
                        React.createElement(Data, { title: "\u7EE7\u627F\u94FE", data: curr.layers })))))));
}
function Reports() {
    const { s, p, open, run, call, act, confirm } = ui(), [page, set] = state('reports');
    return (React.createElement(React.Fragment, null,
        React.createElement(Head, { title: "\u6279\u6B21\u4E0E\u62A5\u544A", sub: "\u6309\u4E8B\u4EF6\u5E8F\u53F7\u751F\u6210\u4E8B\u5B9E\u6E05\u5355\u3002\u672A\u6D4B\u91CF\u7684\u8D44\u6E90\u503C\u4FDD\u7559\u4E3A\u672A\u77E5\u3002" },
            React.createElement(B, { icon: "moon", onClick: () => open(React.createElement(Batch, null)) }, "\u6388\u6743\u6837\u4F8B\u6279\u6B21"),
            React.createElement(Submit, { icon: "report", onClick: () => act('report.save', {}, '已保存阶段报告', (r) => open(React.createElement(ReportView, { r: r }))) }, "\u751F\u6210\u62A5\u544A")),
        React.createElement(Switch, { items: [
                ['reports', '批次与报告'],
                ['trace', '执行轨迹'],
                ['manager', '科研总管'],
            ], value: page, set: set }),
        page === 'reports' ? (React.createElement("div", { className: "columns" },
            React.createElement("div", { className: "stack" },
                React.createElement(Panel, { title: "\u5DF2\u6388\u6743\u6279\u6B21" },
                    s.batch
                        .slice()
                        .reverse()
                        .map((b) => (React.createElement("div", { className: "padded detailStack separated", key: b.id },
                        React.createElement("div", { className: "between" },
                            React.createElement("h3", null,
                                date(b.created, true),
                                " \u00B7 ",
                                b.tasks.length,
                                " \u4E2A\u4EFB\u52A1"),
                            React.createElement(Tag, { s: b.status })),
                        React.createElement("p", null,
                            "\u81F3 ",
                            date(b.expires, true),
                            " \u00B7 ",
                            b.seconds_budget,
                            " \u79D2 \u00B7 ",
                            b.timezone),
                        React.createElement("p", null, b.reason || '按限定范围运行中'),
                        React.createElement(Tasks, { rows: s.task.filter((t) => b.tasks.includes(t.id)) }),
                        b.status === 'active' && (React.createElement("div", { className: "actions" },
                            React.createElement(Submit, { onClick: () => act('report.save', { batch: b.id }, '阶段报告已保存', (r) => open(React.createElement(ReportView, { r: r }))) }, "\u4FDD\u5B58\u9636\u6BB5\u62A5\u544A"),
                            React.createElement(B, { tone: "dangerSoft", onClick: () => confirm('撤销批次', '禁止派发并停止批次中的受管任务，当前现场将保留。', () => act('batch.revoke', { id: b.id, revision: b.revision }), '撤销批次', true) }, "\u64A4\u9500")))))),
                    !s.batch.length && (React.createElement(Empty, { icon: "moon", title: "\u5C1A\u65E0\u6388\u6743\u6279\u6B21", sub: "\u591C\u95F4\u6A21\u5F0F\u9ED8\u8BA4\u5173\u95ED\u3002\u53EA\u6709\u5DF2\u9009\u62E9\u7684\u5408\u6210 CPU \u5019\u9009\u53EF\u53C2\u4E0E\u9694\u79BB\u6F14\u7EC3\u3002" }))),
                React.createElement(Panel, { title: "\u62A5\u544A\u5F52\u6863" },
                    React.createElement("div", { className: "list" }, s.report
                        .slice()
                        .reverse()
                        .map((r) => (React.createElement("button", { key: r.id, onClick: () => run(async () => open(React.createElement(ReportView, { r: await call('report.get', { id: r.id }) }))) },
                        React.createElement(Icon, { name: "report" }),
                        React.createElement("div", { className: "grow" },
                            React.createElement("b", null,
                                r.final ? '批次结报' : '阶段报告',
                                " \u00B7 \u622A\u81F3 #",
                                r.cutoff),
                            React.createElement("p", null, date(r.created, true))),
                        React.createElement(Icon, { name: "right" }))))),
                    !s.report.length && React.createElement(Empty, { title: "\u5C1A\u672A\u751F\u6210\u62A5\u544A", icon: "report" }))),
            React.createElement(Panel, { title: "\u7814\u7A76\u4EA4\u63A5\u5305", sub: "\u5305\u542B\u539F\u6587\u3001\u7EA6\u675F\u3001\u63D0\u4EA4\u3001\u8BC1\u636E\u4E0E\u5F85\u5904\u7406\u4E8B\u9879\u3002" },
                React.createElement("div", { className: "list" }, s.idea.map((i) => (React.createElement("a", { href: exportLink(p.id, i.id), key: i.id },
                    React.createElement("code", null,
                        "I",
                        i.number),
                    React.createElement("span", { className: "grow" }, i.name),
                    React.createElement(Icon, { name: "download" })))))))) : page === 'trace' ? (React.createElement(Trace, null)) : (React.createElement(Manager, null))));
}
function Manager() {
    const { s, open, choose, run } = ui();
    return (React.createElement(Panel, { title: "\u79D1\u7814\u603B\u7BA1 \u00B7 \u9879\u76EE\u6982\u51B5", sub: "\u672C\u5730\u4E8B\u5B9E\u6C47\u603B\u3002\u6A21\u578B\u672A\u63A5\u901A\u65F6\u4E0D\u80FD\u81EA\u52A8\u5BF9\u8BDD\u6216\u66FF\u4F60\u505A\u51B3\u5B9A\u3002" },
        React.createElement("div", { className: "list" }, s.projects.map((x) => (React.createElement("button", { key: x.id, onClick: () => run(() => choose(x.id)) },
            React.createElement(Icon, { name: "folder" }),
            React.createElement("div", { className: "grow" },
                React.createElement("b", null, x.name),
                React.createElement("p", null, x.goal)),
            React.createElement("span", null,
                x.ideas,
                " \u9879\u60F3\u6CD5 \u00B7 ",
                x.pending,
                " \u9879\u5F85\u5BA1 \u00B7 ",
                x.works,
                " \u4EFD\u53EF\u8FD0\u884C\u5DE5\u7A0B"),
            React.createElement(Icon, { name: "right" })))))));
}
function ReportView({ r }) {
    const { p } = ui(), f = r.facts;
    return (React.createElement(Dialog, { wide: true, title: f.title + ' · ' + (f.final ? '批次结报' : '阶段报告'), sub: '截至事件 #' +
            f.cutoff +
            ' · ' +
            new Date(f.generated).toLocaleString('zh-CN', { timeZone: f.timezone || 'UTC', hour12: false }) +
            ' ' +
            (f.timezone || 'UTC'), actions: r.id && (React.createElement("a", { className: "button primary", href: exportLink(p.id, r.id) },
            React.createElement(Icon, { name: "download" }),
            "\u4E0B\u8F7D Markdown")) },
        React.createElement(Note, null,
            f.demo ? '合成样例 · ' : '',
            f.reason,
            "\u3002",
            f.notes),
        React.createElement("div", { className: "form2" },
            React.createElement(Pair, { k: "\u5CF0\u503C\u5185\u5B58", v: f.peak_kib ? f.peak_kib + ' KiB' : '未知' }),
            React.createElement(Pair, { k: "GPU \u5CF0\u503C", v: f.gpu_peak_mib || '未知' }),
            React.createElement(Pair, { k: "\u7D2F\u8BA1\u4F5C\u4E1A\u8017\u65F6", v: f.elapsed_sum != null ? f.elapsed_sum + ' 秒' : '未知' }),
            React.createElement(Pair, { k: "\u4FEE\u590D\u91CD\u8BD5", v: f.retries ?? '未知' })),
        React.createElement("div", { className: "tags" }, Object.entries(f.counts || {}).map(([key, n]) => (React.createElement(Tag, { key: key, s: key },
            label(key),
            " ",
            String(n))))),
        React.createElement("h3", null,
            "\u8FD0\u884C\u4E8B\u5B9E \u00B7 ",
            f.facts.length),
        f.facts.map((x) => (React.createElement("div", { className: "source", key: x.id },
            React.createElement("div", { className: "between" },
                React.createElement("b", null,
                    x.name,
                    " \u00B7 #",
                    x.attempt),
                React.createElement(Tag, { s: x.status })),
            React.createElement("p", null, x.reason),
            React.createElement(Pair, { k: "\u7ED3\u679C", v: React.createElement("code", null, JSON.stringify(x.metrics || {})) }),
            x.comparison && (React.createElement(Pair, { k: '相对同轮尝试 #' + x.comparison.attempt + ' 的差值', v: React.createElement("code", null, JSON.stringify(x.comparison.difference)) })),
            React.createElement(Data, { title: '证据 · ' + short(x.commit), data: x })))),
        React.createElement(Data, { title: '待审与待问 · ' + f.pending.length, data: f.pending }),
        React.createElement(Data, { title: "\u6210\u679C\u56DE\u6267", data: f.works }),
        React.createElement(Data, { title: "\u7814\u7A76\u7ED3\u8BBA\u4E0E\u4F9D\u636E", data: f.conclusions })));
}
function Batch() {
    const { s, p, act, call } = ui(), [f, set, b] = useForm({
        tasks: [],
        seconds_budget: null,
        deadline: '',
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC',
        on_stop: 'save_cancel',
        retries: 0,
    }), [preview, show] = state(null);
    const jobs = s.task.filter((t) => t.status === 'queued' && t.device === 'cpu');
    const params = () => ({
        tasks: f.tasks,
        expires: new Date(f.deadline).getTime() / 1000,
        timezone: f.timezone,
        retries: 0,
        on_stop: f.on_stop,
        seconds_budget: f.seconds_budget,
    });
    return (React.createElement(Dialog, { title: "\u6388\u6743\u9650\u5B9A\u6279\u6B21", sub: "\u53EA\u8FD0\u884C\u5DF2\u6279\u51C6\u4E14\u88AB\u660E\u786E\u9009\u4E2D\u7684\u5408\u6210 CPU \u4EFB\u52A1\u3002", actions: !preview ? (React.createElement(Submit, { disabled: !p.fixture || !f.tasks.length || !f.deadline || !f.seconds_budget, onClick: async () => show(await call('batch.preview', params())) }, "\u9884\u89C8\u8303\u56F4")) : (React.createElement(React.Fragment, null,
            React.createElement(B, { onClick: () => show(null) }, "\u8FD4\u56DE\u4FEE\u6539"),
            React.createElement(Submit, { onClick: () => act('review.request', { kind: 'batch', params: { ...params(), signature: preview.signature } }, '已向 T3 提交限定批次') }, "\u63D0\u4EA4 T3 \u5BA1\u6279"))) },
        React.createElement(Note, { tone: "warn" }, "\u771F\u5B9E\u65E0\u4EBA\u503C\u5B88\u4EFB\u52A1\u3001GPU \u4E0E\u6A21\u578B\u8C03\u7528\u4FDD\u6301\u5173\u95ED\u3002\u6279\u51C6\u540E\u5173\u95ED\u6D4F\u89C8\u5668\u4E5F\u4F1A\u7EE7\u7EED\u8FD0\u884C\u3002\u8BF7\u4FDD\u6301\u670D\u52A1\u548C WSL \u5728\u7EBF\u3002"),
        !preview ? (React.createElement(React.Fragment, null,
            React.createElement(Groups, { items: jobs.map((t) => [
                    t.id,
                    t.name + ' #' + t.attempt + ' · ' + t.timeout + ' 秒 · ' + JSON.stringify(t.config),
                ]), values: f.tasks, set: (v) => set('tasks', v) }),
            !jobs.length && React.createElement("p", null, "\u5F53\u524D\u6CA1\u6709\u6392\u961F\u4EFB\u52A1\u3002\u53EF\u5728\u672A\u5F00\u542F\u4EA4\u4E92\u6388\u6743\u65F6\uFF0C\u5C06\u5DF2\u6279\u51C6\u7684\u8F6E\u6B21\u52A0\u5165\u961F\u5217\u3002"),
            React.createElement(FieldInput, { title: "\u622A\u6B62\u65F6\u95F4\uFF08\u672C\u673A\u65F6\u95F4\uFF09", type: "datetime-local", ...b('deadline') }),
            React.createElement(FieldInput, { title: "\u62A5\u544A\u65F6\u533A", ...b('timezone') }),
            React.createElement(Num, { title: "\u603B\u65F6\u957F\u9884\u7B97\uFF08\u79D2\uFF09", min: 1, max: 43200, ...b('seconds_budget') }),
            React.createElement(Pair, { k: "\u5230\u671F\u6216\u64A4\u9500", v: "\u7ACB\u5373\u7981\u6B62\u65B0\u5DE5\u4F5C\uFF0C\u4FDD\u5B58\u8BCA\u65AD\u5E76\u505C\u6B62" }),
            React.createElement(Pair, { k: "\u91CD\u8BD5", v: "0 \u6B21\uFF0C\u4E0D\u8FFD\u52A0\u8F6E\u6B21" }))) : (React.createElement(React.Fragment, null,
            React.createElement(Pair, { k: "\u4EFB\u52A1\u6570", v: preview.max_jobs }),
            React.createElement(Pair, { k: "\u622A\u6B62", v: date(preview.expires, true) }),
            React.createElement(Pair, { k: "\u9884\u7B97", v: preview.seconds_budget + ' 秒' }),
            React.createElement(Data, { title: "\u5B8C\u6574\u6388\u6743\u6E05\u5355", data: preview, open: true })))));
}
function Trace() {
    const { call, run, open, s } = ui(), [f, set, b] = useForm({ q: '', target: '', topic: '', since: '', until: '' }), [result, show] = state(null);
    const load = async (cursor = 0) => {
        const data = await call('trace.search', {
            ...f,
            since: f.since ? new Date(f.since).toISOString() : '',
            until: f.until ? new Date(f.until).toISOString() : '',
            cursor,
            limit: 24,
        });
        show(data);
    };
    effect(() => {
        run(() => load());
    }, []);
    return (React.createElement(Panel, { title: "\u68C0\u7D22\u53EF\u89C1\u8F68\u8FF9", sub: "\u9ED8\u8BA4\u6309\u7247\u6BB5\u8BFB\u53D6\uFF0C\u4E0D\u91C7\u96C6\u9690\u85CF\u601D\u8003\u8FC7\u7A0B\u3002" },
        React.createElement("div", { className: "padded detailStack" },
            React.createElement("div", { className: "form3" },
                React.createElement(FieldInput, { title: "\u5173\u952E\u8BCD", ...b('q') }),
                React.createElement(FieldInput, { title: "\u5BF9\u8C61 ID", ...b('target') }),
                React.createElement(FieldInput, { title: "\u4E8B\u4EF6\u7C7B\u578B", ...b('topic'), placeholder: "experiment.finished" })),
            React.createElement("div", { className: "form2" },
                React.createElement(FieldInput, { title: "\u5F00\u59CB", type: "datetime-local", ...b('since') }),
                React.createElement(FieldInput, { title: "\u622A\u6B62", type: "datetime-local", ...b('until') })),
            React.createElement("div", { className: "row" },
                React.createElement(Submit, { icon: "search", onClick: () => load() }, "\u68C0\u7D22"),
                result && (React.createElement("small", null,
                    "\u622A\u81F3 #",
                    result.cutoff,
                    " \u00B7 \u5269\u4F59 ",
                    result.remaining,
                    " \u6761"))),
            result && (React.createElement("div", { className: "list" }, result.items.map((x) => (React.createElement("button", { key: x.seq, onClick: () => open(React.createElement(Detail, { title: '事件 #' + x.seq, data: x })) },
                React.createElement("code", null,
                    "#",
                    x.seq),
                React.createElement("div", { className: "grow" },
                    React.createElement("b", null, label(x.topic)),
                    React.createElement("p", null, x.title || x.name || x.reason || x.target)),
                React.createElement("time", null, date(x.created, true)),
                React.createElement(Icon, { name: "right" })))))),
            result?.remaining > 0 && (React.createElement(Submit, { tone: "", onClick: () => load(result.next) }, "\u8BFB\u53D6\u4E0B\u4E00\u9875")))));
}
ReactDOM.createRoot(document.getElementById('root')).render(React.createElement(App, null));

})();
