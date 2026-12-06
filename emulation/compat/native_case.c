/* Independent immutable C-locale upper-case table. Public toupper semantics;
 * actual retained ARM caller loads a pointer then signed16-bit indexed values.
 * Only EOF and unsigned-byte inputs are qualified. No vendor table is copied,
 * extended locale, negative-char extension or classification-bit ABI claimed. */
static short ss_c_upper_storage[257];
static const short *ss_c_upper_table=ss_c_upper_storage+1;
static unsigned ss_c_upper_ready;
static uintptr_t ss_native_upper_table(void){unsigned i;
 if(!ss_c_upper_ready){ss_c_upper_storage[0]=-1;for(i=0;i<256;i++)ss_c_upper_storage[i+1]=(short)(i>='a'&&i<='z'?i-'a'+'A':i);ss_c_upper_ready=1;}
 return (uintptr_t)&ss_c_upper_table;
}
static void ss_native_upper_probe(void){
 static const struct {int input,output;} cases[]={{-1,-1},{0,0},{'a','A'},{'z','Z'},{'A','A'},{'Z','Z'},{'@','@'},{'[','['},{'`','`'},{'{','{'},{'0','0'},{' ',' '},{'_','_'},{127,127},{128,128},{255,255}};
 unsigned i;ss_native_upper_table();for(i=0;i<sizeof(cases)/sizeof(*cases);i++)if(ss_c_upper_table[cases[i].input]!=cases[i].output)fail("Native C-locale upper case");
 text("SS_NATIVE_C_UPPER_CASE_EOF_ASCII_HIGH_BYTES_PASS\n");
}
