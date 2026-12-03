#include "syncscan/platform.h"
/* Production application entry point. Native rendering/input/vehicle providers
 * remain platform adapters; portable host execution is not a QNX qualification. */
int main(int argc, char **argv) { return ss_product_main(argc,argv,0); }
