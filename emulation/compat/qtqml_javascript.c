/* Owned public-ABI caller of the actual original QJSEngine evaluator.
 * Public5.6.3 QJSValue has one quintptr and a nontrivial destructor: ARM returns
 * it through an explicit result pointer. QString::clear performs real reference
 * release; no guessed parser, result, compiler, string ownership or error value.
 */
static void ss_qtqml_javascript(void *engine){
#ifdef SS_QML_MATH_POINTER_EDGE
 ss_native_dtest((const double *)0x60000000);fail("Invalid classification pointer returned");
#endif
#ifdef SS_COMPAT_NATIVE_MATH
 {double value;uint64_t bits;*__get_errno_ptr()=17;
 if(ss_native_floor(3.75)!=3||ss_native_floor(-3.25)!=-4||ss_native_floor(0x1p52)!=0x1p52||*__get_errno_ptr()!=17)fail("Actual native floor values/errno");
 value=ss_native_floor(-0.0);memcpy(&bits,&value,8);if(bits!=((uint64_t)1<<63))fail("Actual native floor negative zero");
 value=ss_native_floor(__builtin_nan(""));if(value==value)fail("Actual native floor NaN");
 value=ss_native_floor(__builtin_inf());if(value!=__builtin_inf())fail("Actual native floor infinity");
 if(ss_native_fmod(7.5,2)!=1.5||ss_native_fmod(-7.5,2)!=-1.5||ss_native_fmod(7.5,-2)!=1.5||ss_native_fmod(0x1p1023,3)!=2)fail("Actual native fmod values");
 value=ss_native_fmod(-0.0,2);memcpy(&bits,&value,8);if(bits!=((uint64_t)1<<63))fail("Actual native fmod negative zero");
 *__get_errno_ptr()=0;value=ss_native_fmod(1,0);if(value==value||*__get_errno_ptr()!=33)fail("Actual native fmod domain errno");
 *__get_errno_ptr()=17;if(ss_native_fabs(-3.5)!=3.5||ss_native_fabs(-__builtin_inf())!=__builtin_inf()||*__get_errno_ptr()!=17)fail("Actual native fabs values/errno");
 value=ss_native_fabs(-0.0);memcpy(&bits,&value,8);if(bits)fail("Actual native fabs zero");
 value=ss_native_fabs(__builtin_nan(""));if(value==value)fail("Actual native fabs NaN");
 {static const struct {uint64_t bits;short code;} classes[]={
 {0,0},{(uint64_t)1<<63,0},{0x3ff0000000000000ULL,-1},{0xbff0000000000000ULL,-1},
 {0x0010000000000000ULL,-1},{0x7fefffffffffffffULL,-1},{1,-2},{0x8000000000000001ULL,-2},
 {0x7ff0000000000000ULL,1},{0xfff0000000000000ULL,1},{0x7ff8000000000000ULL,2},{0x7ff0000000000001ULL,2}};
 unsigned i;for(i=0;i<sizeof(classes)/sizeof(*classes);i++){uint64_t after;memcpy(&value,&classes[i].bits,8);if(ss_native_dtest(&value)!=classes[i].code)fail("Native binary64 classification");memcpy(&after,&value,8);if(after!=classes[i].bits)fail("Native classification changed input");if((ss_native_dsign(value)!=0)!=(int)(classes[i].bits>>63))fail("Native binary64 sign");}
 text("SS_NATIVE_BINARY64_CLASSIFICATION_ALL_CLASSES_PRESERVATION_PASS\n");}
 text("SS_ACTUAL_NATIVE_FREE_FLOOR_FMOD_FABS_VALUES_SPECIALS_ERRNO_PASS\n");}
#endif
#ifdef SS_COMPAT_NATIVE_STRTOD
 {char source[]="12.5tail",invalid[]="not-a-number",overflow[]="1e400",underflow[]="1e-4000",hex[]="  -0x1.8p+1!",nan[]="nan";char *end=0;double value;
 *__get_errno_ptr()=17;value=ss_native_strtod(source,&end);if(value!=12.5||end!=source+4||*__get_errno_ptr()!=17)fail("Native numeric value/end/errno");
 value=ss_native_strtod(hex,&end);if(value!=-3||*end!='!')fail("Native hex numeric parsing");
 value=ss_native_strtod(invalid,&end);if(value!=0||end!=invalid)fail("Native nonnumeric end");
 value=ss_native_strtod(overflow,&end);if(value<=1e300||*__get_errno_ptr()!=34||*end)fail("Native numeric overflow");
 *__get_errno_ptr()=0;value=ss_native_strtod(underflow,&end);if(value!=0||*__get_errno_ptr()!=34||*end)fail("Native numeric underflow");
 value=ss_native_strtod(nan,&end);if(value==value||*end)fail("Native numeric NaN");
 end=0;if(ss_native_strtod((void *)0x60000000,&end)!=0||*__get_errno_ptr()!=14||end)fail("Native numeric invalid source");
 if(ss_native_strtod(source,(void *)0x60000000)!=0||*__get_errno_ptr()!=14)fail("Native numeric invalid end storage");
 {char *large=malloc(4096);if(!large)fail("Numeric limit fixture allocation");memset(large,'1',4096);end=0;
 if(ss_native_strtod(large,&end)!=0||*__get_errno_ptr()!=79||end)fail("Native numeric input bound");free(large);}
 text("SS_ACTUAL_NATIVE_FREE_STRTOD_VALUE_END_RANGE_POINTER_PASS\n");}
#endif
 void (*decode)(void *,const char *,int)=(void *)exported("_ZN7QString15fromUtf8_helperEPKci");
 void (*clear)(void *)=(void *)exported("_ZN7QString5clearEv");
 void (*evaluate)(void *,void *,const void *,const void *,int)=(void *)exported("_ZN9QJSEngine8evaluateERK7QStringS2_i");
 _Bool (*is_error)(const void *)=(void *)exported("_ZNK8QJSValue7isErrorEv");
 _Bool (*is_number)(const void *)=(void *)exported("_ZNK8QJSValue8isNumberEv");
 int (*to_int)(const void *)=(void *)exported("_ZNK8QJSValue5toIntEv");
 void (*destroy)(void *)=(void *)exported("_ZN8QJSValueD1Ev");
 void (*collect)(void *)=(void *)exported("_ZN9QJSEngine14collectGarbageEv");
 static const struct {const char *source;int value,error;} vectors[]={
  {"1 + 2",3,0},
  {"(function(){var total=0;for(var i=0;i<100;i++)total+=i;return total;})()",4950,0},
  {"(function(){var x={n:17};return (function(y){return x.n+y;})(25);})()",42,0},
  {"JSON.parse('{\"n\":17}').n + [1,2,3].length",20,0},
  {"new Date(Date.UTC(2000,1,29)).getUTCDate()",29,0},
  {"new Date(-1).getUTCFullYear()",1969,0},
  {"(1 / (-0) === -Infinity) ? 1 : 0",1,0},
  {"function (",0,1},
  {"(function(){throw new Error('owned test');})()",0,1},
  {"6 * 7",42,0}};
 unsigned cycle;const char *name="syncscan-owned-eval.js";
 for(cycle=0;cycle<sizeof(vectors)/sizeof(*vectors);cycle++){
  struct ss_qt_string script={0},filename={0};struct {u32 before,value,after;} result={0x4a533031,0,0x4a533032};
  const char *source=vectors[cycle].source;
  decode(&script,source,(int)strlen(source));decode(&filename,name,(int)strlen(name));
  printf("SS_ORIGINAL_QJSENGINE_EVALUATE_ENTER:%u\n",cycle);evaluate(&result.value,engine,&script,&filename,1);printf("SS_ORIGINAL_QJSENGINE_EVALUATE_RETURN:%u\n",cycle);
  if(result.before!=0x4a533031||result.after!=0x4a533032)fail("Original QJSValue result bound");
  if(vectors[cycle].error){if(!is_error(&result.value))fail("Actual original JavaScript error absent");}
  else if(is_error(&result.value)||!is_number(&result.value)||to_int(&result.value)!=vectors[cycle].value)fail("Actual original JavaScript result");
  destroy(&result.value);clear(&script);clear(&filename);collect(engine);
  printf("SS_ORIGINAL_JAVASCRIPT_VECTOR_PASS:%u EXPECTED:%d ERROR:%d\n",cycle,vectors[cycle].value,vectors[cycle].error);
 }
 text("SS_ORIGINAL_QJSENGINE_REAL_EVALUATION_VALUE_RECLAIM_PASS\n");
}
