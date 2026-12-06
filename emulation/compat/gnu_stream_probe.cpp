/* Owned functional test of actual GNU streams, not a constructor-success stub. */
#include <iostream>
#include <sstream>
#include <iomanip>
#include <string>
extern "C" int ss_stream_number_probe(void);
extern "C" int ss_stream_syscall_probe(void);
#ifdef SS_FREE_TIME_API
extern "C" int ss_free_timezone_probe(void);
#endif
extern "C" int ss_stream_probe(void){
#ifdef SS_FREE_TIME_API
 if(ss_free_timezone_probe())return 7;
#endif
 if(ss_stream_number_probe())return 5;
 // Separate GNU byte/wide buffers: do not mix C FILE orientations.
 std::ios::sync_with_stdio(false);
 std::cout << "SS_GNU_REAL_STREAM_OUTPUT:" << 17 << '\n';
 std::cerr << "SS_GNU_REAL_STREAM_ERROR:" << 19 << '\n';
 std::wcout << L"SS_GNU_REAL_WIDE_OUTPUT:" << 23 << L'\n';
 std::ostringstream formatted;formatted << std::fixed << std::setprecision(2) << 3.5;
 if(formatted.str()!="3.50")return 1;
 std::istringstream parsed("42 3.5");int i=0;double d=0;parsed>>i>>d;
 if(i!=42||d!=3.5||parsed.fail())return 2;
 if(std::cin.get()!=std::char_traits<char>::eof()||!std::cin.eof())return 3;
 std::cout.flush();std::cerr.flush();std::wcout.flush();
 if(!std::cout||!std::cerr||!std::wcout)return 4;
 if(ss_stream_syscall_probe())return 6;
 return 0;
}
