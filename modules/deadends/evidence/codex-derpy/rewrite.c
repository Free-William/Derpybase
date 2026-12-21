// gcc -Wall rewrite.c -lyaml -o rewrite && ./rewrite
#include <yaml.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    const unsigned char input[] =
        "version: 2\nmodels:\n  - name: visits\n"
        "    description: old # owner: keep until migration\n"
        "    meta: {team: care}\n    columns:\n"
        "      - name: id\n        tests: [unique]\n";
    yaml_parser_t parser;
    yaml_document_t doc;
    yaml_emitter_t emitter;
    unsigned char output[4096] = {0};
    size_t size = 0;
    assert(yaml_parser_initialize(&parser));
    yaml_parser_set_input_string(&parser, input, sizeof input - 1);
    assert(yaml_parser_load(&parser, &doc));
    yaml_parser_delete(&parser);
    int changed = 0;
    for (yaml_node_t *p = doc.nodes.start; p < doc.nodes.top; ++p) {
        if (p->type == YAML_SCALAR_NODE && !strcmp((char *)p->data.scalar.value, "old")) {
            memcpy(p->data.scalar.value, "new", 3);
            ++changed;
        }
    }
    assert(changed == 1);
    assert(yaml_emitter_initialize(&emitter));
    yaml_emitter_set_output_string(&emitter, output, sizeof output - 1, &size);
    assert(yaml_emitter_dump(&emitter, &doc));
    assert(yaml_emitter_close(&emitter));
    yaml_emitter_delete(&emitter);
    assert(size < sizeof output);
    puts((char *)output);
    assert(strstr((char *)output, "description: new"));
    assert(!strstr((char *)output, "# owner"));
    puts("Rewrite lost the owner's migration comment.");
    // Control for this fixed-width fixture only.
    unsigned char patch[sizeof input];
    memcpy(patch, input, sizeof input);
    memcpy(strstr((char *)patch, "old"), "new", 3);
    assert(strstr((char *)patch, "new # owner: keep until migration"));
}
